"""Additional challenge cases written after the initial 12-case run."""
import unittest
from test_billing import clock
from model import Billing, Invoice, Milestone, PaymentLine

class ChallengeTests(unittest.TestCase):
    def test_invoice_paid_between_bounce_and_redelivery(self):
        b=Billing()
        b.register(Invoice("A","Hotel",150000,150000,{},clock(14,10)))
        b.links["action"]=("Hotel","A",1,150000)
        b.send_bill("A","Hotel",150000,"action")
        bounced=b.outbox[0]
        b.delivery_result(bounced,"hard bounce")
        line=PaymentLine("ach","ach99","Hotel","A",150000,0)
        b.settle("bank99",150000,[line])
        b.authorize("apply",line.key,"A",150000)
        b.apply(line.key,"A",150000)
        self.assertFalse(b.redeliver(bounced,"verified contact",verified=True))
        self.assertEqual(len(b.outbox),1)

    def test_posting_identity_conflicts_while_work_is_queued(self):
        from model import Order, Posting
        b=Billing()
        b.register(Invoice("A","Hotel",300000,150000,{"Hotel":150000},clock(14,10)))
        b.orders["Hotel"]=Order("A",accepted=True)
        line=PaymentLine("ach","p","Hotel","A",180000,0)
        b.settle("s",180000,[line])
        b.authorize("apply",line.key,"A",180000)
        b.apply(line.key,"A",180000)
        b.authorize("allocate","A",(("Hotel",180000),))
        b.allocate("A",{"Hotel":180000})
        b.reverse(Posting("bank","r",line.key,10000,"Hotel"))
        b.receive_coverage(b.coverage("A"))
        self.assertEqual(b.orders["Hotel"].schedule,"eligible")
        with self.assertRaises(ValueError):
            b.reverse(Posting("bank","r",line.key,50000,"Hotel"))
        self.assertEqual(b.credit("A"),170000)
        self.assertEqual(b.dispatch("Hotel"),"hold")
        self.assertTrue({"Samuel","Helen","Mateo"} <= b.notices[-1]["to"])

    def test_intake_and_completion_notifications_both_missing(self):
        b=Billing()
        m=Milestone("hotel","final","Hotel",200000)
        # Sales has the signed milestone; the simulated billing queue lost intake.
        b.track_final(m)
        b.billing.pop(m.key)
        b.current.pop(m.key)
        b.complete("hotel",all_field=True,all_assets=False,deliver=False)
        self.assertEqual(b.missing_due(),[m.key])
        b.recover_missing()
        b.recover_missing()
        with self.assertRaises(ValueError): b.issue(m)
        b.authorize("invoice",*m.instruction)
        b.issue(m)
        self.assertEqual(b.recoveries,[m.key])
        self.assertEqual(len(b.issued),1)

if __name__=="__main__":
    unittest.main(verbosity=2)
