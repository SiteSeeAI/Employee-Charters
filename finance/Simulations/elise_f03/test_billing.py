"""Synthetic Finance receiving tests. All amounts are integer USD cents."""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from model import Billing, Invoice, Milestone, Order, Posting, PaymentLine, Delivery

CENTRAL = ZoneInfo("America/Chicago")
def clock(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=CENTRAL)

class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.b = Billing()
        self.g = Invoice("104", "Group", 300000, 150000,
                         {"Harbor": 90000, "Cedar": 60000}, clock(14, 10))
        self.b.register(self.g)
        for name in self.g.required:
            self.b.orders[name] = Order("104", accepted=True)
        self.pay = PaymentLine("card", "a1", "Group", "104", 150000, 1500)

    def deposit(self):
        self.b.settle("bank701", 148500, [self.pay])
        self.b.authorize("apply", ("card", "a1"), "104", 150000)
        self.b.apply(("card", "a1"), "104", 150000)
        self.b.authorize("allocate", "104", (("Cedar", 60000), ("Harbor", 90000)))
        self.b.allocate("104", {"Harbor":90000, "Cedar":60000})

    def test_group_gate_fee_and_authority(self):
        self.b.settle("bank701", 148500, [self.pay])
        with self.assertRaises(ValueError):
            self.b.apply(("card","a1"), "104", 150000)
        self.b.authorize("apply", ("card","a1"), "104", 150000)
        self.b.apply(("card","a1"), "104", 150000)
        self.assertEqual(self.b.funded("104"), set())
        with self.assertRaises(ValueError):
            self.b.allocate("104", {"Harbor":90000, "Cedar":60000})
        self.b.authorize("allocate", "104", (("Cedar",60000),("Harbor",90000)))
        self.b.allocate("104", {"Harbor":90000, "Cedar":60000})
        self.assertEqual(self.b.funded("104"), {"Harbor","Cedar"})
        self.assertEqual((self.b.bank_cash, self.b.company_fee, self.b.principal("104")),
                         (148500,1500,150000))
        self.assertEqual(self.b.bill_due("104", due=False), 0)
        self.assertEqual(self.b.bill_due("104", due=True), 150000)

    def test_wrong_link_revision_and_recipient(self):
        self.b.links["old"] = ("Group","104",0,150000)
        self.b.links["other"] = ("Other","104",1,150000)
        self.b.links["wrong-amount"] = ("Group","104",1,300000)
        for token in ("old","other","wrong-amount"):
            self.assertFalse(self.b.send_bill("104","Group",150000,token))
        self.assertEqual(self.b.outbox, [])
        self.b.links["current"] = ("Group","104",1,150000)
        self.assertTrue(self.b.send_bill("104","Group",150000,"current"))
        self.assertTrue(self.b.send_bill("104","Group",150000,"current"))
        self.assertEqual(len(self.b.outbox), 1)
        self.assertEqual(len(self.b.invoices), 1)

    def test_copy_return_common_source_and_duplicate_issue(self):
        m = Milestone("contract4","group milestone","Group",300000)
        self.b.intake(m, signed=True, due=True, copy_complete=False)
        self.assertEqual(self.b.fulfillment[m.key], "return copy to Felix")
        self.assertEqual(self.b.billing[m.key], "ready for decision")
        with self.assertRaises(ValueError): self.b.issue(m)
        self.b.authorize("invoice",*m.instruction)
        issued = self.b.issue(m)
        self.b.intake(m,signed=True,due=True,copy_complete=True)
        self.assertEqual(self.b.issue(m), issued)
        self.b.intake(m,signed=False,due=True,copy_complete=True)
        self.assertEqual(self.b.billing[m.key],"return signed source via Felix to Monica")
        self.assertEqual(self.b.fulfillment[m.key],"hold dependent scope")
        with self.assertRaises(ValueError): self.b.issue(m)
        self.b.intake(m,signed=True,due=True,copy_complete=True)
        self.assertEqual(self.b.issue(m), issued)
        self.assertEqual(len(self.b.issued),1)

    def test_changed_amount_stale_personal_decision(self):
        first=Milestone("estate","final","Owner",200000)
        changed=Milestone("estate","final","Owner",220000,2)
        self.b.intake(first,signed=True,due=True)
        self.b.authorize("invoice",*first.instruction)
        self.b.intake(changed,signed=True,due=True)
        with self.assertRaises(ValueError): self.b.issue(first)
        with self.assertRaises(ValueError): self.b.issue(changed)
        self.assertEqual(self.b.issued,{})
        self.b.authorize("invoice",*changed.instruction)
        self.assertTrue(self.b.issue(changed))

    def test_reversal_replay_and_dispatch(self):
        self.deposit()
        other=Invoice("105","Other",120000,60000,{"Third":60000},clock(14,10))
        self.b.register(other)
        self.b.orders["Third"]=Order("105",accepted=True)
        self.b.settle("ach55",60000,[PaymentLine("ach","p3","Other","105",60000,0)])
        self.b.authorize("apply",("ach","p3"),"105",60000)
        self.b.apply(("ach","p3"),"105",60000)
        self.b.authorize("allocate","105",(("Third",60000),))
        self.b.allocate("105",{"Third":60000})
        old=self.b.coverage("104")
        self.b.receive_coverage(old)
        self.b.orders["Harbor"].commitments.append(("booked travel",27000))
        self.b.orders["Harbor"].dispatched=True
        self.b.reverse(Posting("operating","702",("card","a1"),40000,"Harbor"))
        self.b.receive_coverage(self.b.coverage("104"))
        self.b.receive_coverage(old)
        self.assertEqual(self.b.credit("104"),110000)
        self.assertEqual(self.b.funded("104"),set())
        self.assertEqual(self.b.funded("105"),{"Third"})
        self.assertEqual(self.b.orders["Cedar"].schedule,"held")
        self.assertEqual(self.b.dispatch("Harbor"),"obtain provider status")
        self.assertEqual(self.b.dispatch("Cedar"),"hold")
        self.assertEqual(self.b.orders["Harbor"].commitments,[("booked travel",27000)])
        before=len(self.b.notices)
        self.b.reverse(Posting("operating","702",("card","a1"),40000,"Harbor"))
        self.assertEqual((self.b.credit("104"),len(self.b.notices)),(110000,before))
        self.b.reverse(Posting("operating","703",("card","a1"),40000,None))
        self.assertEqual((self.b.credit("104"),self.b.principal("104")),(70000,230000))
        self.assertTrue(self.b.unattributed)
        self.assertTrue({"Mateo","Helen","Felix","Anthony"} <= self.b.notices[-1]["to"])
        self.assertEqual(self.b.money_transfers,[])

    def test_stale_collection_and_unknown_previous_delivery(self):
        self.deposit()
        request=self.b.queue_demand("104",due=True)
        self.b.dispute("104",50000)
        self.assertEqual(self.b.dispatch_demand(request),"superseded")
        self.assertEqual(self.b.demands,[])
        now=self.b.queue_demand("104",due=True)
        self.assertEqual(now[2],100000)
        self.assertEqual(self.b.dispatch_demand(now),"submitted")
        self.assertEqual(self.b.dispatch_demand(now),"reconcile original delivery")
        self.assertEqual(len(self.b.demands),1)

    def test_real_estate_distinct_triggers(self):
        estate=Invoice("down","Owner",200000,200000,{"Residence":200000},clock(14,10))
        self.b.register(estate)
        self.b.orders["Residence"]=Order("down",accepted=True)
        for n in (1,2):
            line=PaymentLine("ach",str(n),"Owner","down",100000,0)
            self.b.settle("estate"+str(n),100000,[line])
            self.b.authorize("apply",line.key,"down",100000)
            self.b.apply(line.key,"down",100000)
            amt=100000*n
            self.b.authorize("allocate","down",(("Residence",amt),))
            self.b.allocate("down",{"Residence":amt})
            self.assertEqual(self.b.funded("down"),set() if n==1 else {"Residence"})
        m=Milestone("residence","final","Owner",200000)
        self.b.track_final(m)
        self.b.complete("residence",all_field=False,all_assets=False)
        self.assertEqual(self.b.missing_due(),[])
        self.b.complete("residence",all_field=True,all_assets=False)
        self.assertFalse(self.b.vendor_clock("residence"))
        with self.assertRaises(ValueError): self.b.issue(m)
        self.b.authorize("invoice",*m.instruction)
        expected=self.b.issue(m)
        self.b.complete("residence",all_field=True,all_assets=True)
        self.assertTrue(self.b.vendor_clock("residence"))
        self.assertEqual(self.b.issue(m),expected)
        self.assertEqual(len(self.b.issued),1)

    def test_missing_completion_message_and_daily_sweep(self):
        m=Milestone("residence","final","Owner",200000)
        self.b.track_final(m)
        self.b.complete("residence",all_field=True,all_assets=False,deliver=False)
        self.assertEqual(self.b.billing[m.key],"track future")
        self.assertEqual(self.b.missing_due(),[m.key])
        self.b.recover_missing()
        self.b.recover_missing()
        self.assertEqual(self.b.recoveries,[m.key])
        with self.assertRaises(ValueError): self.b.issue(m)
        self.b.authorize("invoice",*m.instruction)
        self.b.issue(m)
        self.assertEqual(self.b.missing_due(),[])
        self.assertEqual(len(self.b.issued),1)
        self.assertEqual(self.b.outbox,[])

    def test_two_genuine_payments_one_remaining_balance(self):
        self.deposit()
        for rail,ref in (("card","two"),("ach","three")):
            line=PaymentLine(rail,ref,"Group","104",150000,0)
            self.b.settle(ref,150000,[line])
            self.b.settle(ref,150000,[line])
        self.b.authorize("apply",("card","two"),"104",150000)
        self.b.apply(("card","two"),"104",150000)
        self.b.authorize("apply",("ach","three"),"104",150000)
        with self.assertRaises(ValueError): self.b.apply(("ach","three"),"104",150000)
        self.assertEqual(self.b.bill_due("104",due=True),0)
        self.assertEqual(self.b.unapplied(("ach","three")),150000)
        self.assertEqual(self.b.money_transfers,[])
        self.assertEqual(self.b.owner_of_surplus(("ach","three")),"Helen")

    def test_pooled_settlement_wrong_legal_payers(self):
        a=PaymentLine("card","ha","Payer A","A",90000,900)
        b=PaymentLine("card","cb","Payer B","B",60000,600)
        for line in (a,b):
            self.b.register(Invoice(line.invoice,line.payer,line.gross,line.gross,{},clock(14,10)))
        self.b.settle("batch",148500,[a,b])
        for line in (a,b):
            self.b.authorize("apply",line.key,"104",line.gross)
            with self.assertRaises(ValueError): self.b.apply(line.key,"104",line.gross)
            self.b.authorize("apply",line.key,line.invoice,line.gross)
            self.b.apply(line.key,line.invoice,line.gross)
        self.assertEqual((self.b.credit("104"),self.b.funded("104")),(0,set()))
        self.assertEqual((self.b.credit("A"),self.b.credit("B")),(90000,60000))
        self.assertEqual((self.b.bank_cash,self.b.company_fee),(148500,1500))
        with self.assertRaises(ValueError): self.b.settle("second batch",89100,[a])
        self.assertEqual(self.b.bank_cash,148500)

    def test_posting_before_expiry_discovered_after_reassignment(self):
        deadline=clock(14,10)
        self.b.slot_owner="Hotel B"
        r=self.b.slot_review("104",clock(14,9,58),clock(14,10,6))
        self.assertEqual((r["timing"],r["slot"],r["owner"]),
                         ("posted on time","reassigned","Mateo"))
        self.assertEqual(r["deadline"],deadline)
        self.assertEqual(self.b.slot_owner,"Hotel B")
        late=self.b.slot_review("104",clock(14,10,1),clock(14,10,6))
        self.assertEqual(late["timing"],"posted late")
        self.assertEqual(self.b.slot_review("104",None,clock(14,10,6))["timing"],"unverified")

    def test_confirmed_bounce_and_redelivery(self):
        self.b.links["current"]=("Group","104",1,150000)
        self.b.send_bill("104","Group",150000,"current")
        original=self.b.outbox[0]
        self.b.delivery_result(original,"hard bounce")
        self.b.delivery_result(original,"hard bounce")
        self.assertEqual(self.b.delivery_tasks,[(original,"Felix","verify bill-to")])
        self.assertTrue({"Anthony","Mateo"} <= self.b.notices[-1]["to"])
        self.assertEqual(self.b.invoices["104"].deadline,clock(14,10))
        self.assertFalse(self.b.redeliver(original,"unchecked inbox",verified=False))
        self.assertTrue(self.b.redeliver(original,"verified inbox",verified=True))
        self.assertTrue(self.b.redeliver(original,"verified inbox",verified=True))
        self.assertEqual([d.invoice for d in self.b.outbox],["104","104"])
        self.assertEqual(self.b.outbox[1].link,"current")
        self.assertEqual(len(self.b.invoices),1)
        self.assertEqual(self.b.money_transfers,[])

if __name__=="__main__":
    unittest.main(verbosity=2)
