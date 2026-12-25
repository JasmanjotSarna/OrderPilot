import {sleep} from 'k6';
import http from 'k6/http';
import {Trend,Rate,Counter} from 'k6/metrics';
import {b64decode} from 'k6/encoding';
const vus=Number(__ENV.USERS);
if (![1,10,25,50,100,250,500].includes(vus)||!__ENV.RUN) throw Error('Use a supported size and unique RUN');
const api='http://127.0.0.1:8137';
const order=new Trend('order_ms',true), upload=new Trend('upload_ms',true), enqueue=new Trend('enqueue_ms',true), total=new Trend('submit_ms',true);
const failures=new Rate('workflow_failed'),ok=new Counter('accepted');
export const options={scenarios:{burst:{executor:'per-vu-iterations',vus,iterations:1,maxDuration:'3m'}},summaryTrendStats:['med','p(95)','p(99)','max'],thresholds:{workflow_failed:['rate==0']}};
const image=b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=');
export default function(){
 const key=__ENV.RUN+'-'+__VU;
 const opts={headers:{'X-VU':String(__VU),'Content-Type':'application/json','Idempotency-Key':key}};
 function post(path,data){
  let r=http.post(api+path,JSON.stringify(data),opts);
  if(__ENV.RETRY==='1'&&path==='/orders'){
   for(let i=0;i<3&&r.status===0;i++){
    sleep((0.5+Math.random())*2**i);
    r=http.post(api+path,JSON.stringify(data),opts);
   }
  }
  if(r.status<200||r.status>=300)throw Error(path+' '+r.status);
  return r.json();
 }
 const start=Date.now();
 try{
  const id=post('/orders',{raw:'Bhai W1 3 pcs bhej dena',customer:'Synthetic '+__VU});
  order.add(Date.now()-start);
  const t=Date.now();
  const ticket=post('/orders/'+id+'/upload',{mime:'image/png',size:image.byteLength});
  if(!ticket.url.startsWith(api+'/object/') || http.put(ticket.url,image,{headers:{'Content-Type':'image/png'}}).status!==200)throw Error('PUT');
  post('/uploads/'+ticket.ticket+'/complete',{});
  upload.add(Date.now()-t);
  const q=Date.now();
  post('/ai/suggest',{source:'Wire red',consent:true});
  enqueue.add(Date.now()-q);
  total.add(Date.now()-start);
  ok.add(1);failures.add(false);
 }catch(e){failures.add(true);if(__VU<5)console.error(String(e));}
}
export function handleSummary(data){
 const out={duration:data.state.testRunDurationMs};
 for(const k of ['order_ms','upload_ms','enqueue_ms','submit_ms','workflow_failed','accepted','http_req_failed','http_reqs'])out[k]=data.metrics[k]?.values;
 return {stdout:JSON.stringify(out)+'\n',['load/private/'+__ENV.RUN+'.json']:JSON.stringify(out)};
}
