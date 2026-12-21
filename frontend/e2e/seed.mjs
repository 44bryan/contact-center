// Adds synthetic conversations to a TEST database so that queues, alerts and charts can be reviewed.
import { URL_, TOK } from './app.mjs';
const rows = [['whatsapp', 'I want to speak to a person please'], ['whatsapp', 'Sudden loss of vision in my left eye since this morning'], ['webchat', 'How much is a consultation?'], ['webchat', 'I want to make a complaint about the waiting time'], ['sms', 'Je voudrais parler à un agent'], ['whatsapp', 'Where is the hospital located?'], ['webchat', 'Can I book an appointment?'], ['sms', 'What are your opening hours?'], ['whatsapp', 'My eye is very painful and red after surgery']];
let i = 0;
for (const [channel, text] of rows) {
  const r = await fetch(URL_ + '/api/v1/simulator/inbound', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + TOK.admin }, body: JSON.stringify({ channel, text, phone: `+2376000000${10 + i++}`, name: `Test Patient ${i}` }) });
  console.log(r.status, channel, (await r.text()).slice(0, 90));
}
