"""Additional diagnostics, excluded from the locked blind score."""
from run_cases import Engine,event,timestamp
t=lambda h:timestamp('06',h)
x=Engine(':memory:')
x.handle(event('receipt','customer_signed','JQ',t('20:12:08'),version='JQ-4'))
s=x.handle(event('wake','tick','JQ',t('23:19')))
reminders=[i for i in s['actions'] if i['kind']=='remind_founder']
print('Reminders emitted on one late wake:',len(reminders),[i['time'] for i in reminders])
x=Engine(':memory:')
x.handle(event('invoice','invoice','PC-71',t('11:00'),order='PC-9',total=14400))
x.handle(event('funded','deposit','PC-71',t('12:00'),order='PC-9',change=7200))
for delivery in ['delivery-a','delivery-b']:
 s=x.handle(event(delivery,'deposit','PC-71',t('13:00'),order='PC-9',change=-1200,bank_reference='one-confirmed-reversal'))
print('Shortfall after two delivery IDs for one bank reversal:',s['state']['deposit_shortfalls']['PC-9'],'USD; expected 1200 USD')
