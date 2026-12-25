import http from 'k6/http';
import {sleep} from 'k6';
import {b64encode} from 'k6/encoding';
import {Trend,Rate,Counter} from 'k6/metrics';
const api='http://127.0.0.1:8137', mode=__ENV.MODE, steady=mode==='sustained';
const names=['dashboard','search','text','edit','approve','import','background','history'];
const trends=Object.fromEntries(names.map(n=>[n,new Trend(n+'_ms',true)]));
const failed=new Rate('workflow_failed'),ok=new Counter('accepted'),orders=new Counter('orders_saved');
const vus=Number(__ENV.USERS);
export const options={scenarios:{test:steady?{executor:'constant-vus',vus,duration:'15m'}:{executor:'per-vu-iterations',vus,iterations:1,maxDuration:'3m'}},summaryTrendStats:['med','p(95)','p(99)','max'],thresholds:{workflow_failed:['rate==0']}};
export default function(){
 const key=__ENV.RUN+'-'+__VU+'-'+__ITER;
 const sized=['97','98','99','100'].includes(mode);
 const subject=sized?Number(mode)+100*((__VU-1)%5):mode==='skew'?1:mode==='shared'||(mode==='uneven'&&__VU<=35)?1+100*((__VU-1)%5):__VU;
 const opts={headers:{'X-VU':String(subject),'Content-Type':'application/json','Idempotency-Key':key}};
 function call(name,path,body,verb){
  let start=Date.now();
  let r=http.request(verb||(body?'POST':'GET'),api+path,body?JSON.stringify(body):null,opts);
  trends[name].add(Date.now()-start);
  if(r.status<200||r.status>=300)throw Error(path+' '+r.status+' '+String(r.body).slice(0,100));
  return r.body?r.json():null;
 }
 try{
  const task=steady||mode==='mixed'?names[(__VU+__ITER)%8]:mode;
  if(sized)call('search','/products?q=W99999');
  else if(task==='dashboard')call(task,'/dashboard');
  else if(task==='history')call(task,'/orders');
  else if(task==='search')call(task,'/products?q=wire');
  else if(task==='background')call(task,'/ai/suggest',{source:'Wire red',consent:true});
  else if(task==='import'){
   const content=b64encode('SKU,Product Name\n'+key+',Test item '+key+'\n');
   const preview=call(task,'/imports',{content});
   call(task,'/imports',{content,confirm:preview.digest});
  }else{
   let id=call('text','/orders',{raw:'W1 3 pcs',customer:'Fixture'});
   orders.add(1);
   if(task==='edit'||task==='approve'){
    const row=call('history','/orders/'+id).lines[0];
    call(task,'/orders/'+id,{revision:0,status:task==='edit'?'Pending':'Approved',lines:[{product_id:row.product_id,source:'W1',quantity:4,unit:'pcs'}]},'PUT');
   }
  }
  failed.add(false);ok.add(1);
 }catch(e){failed.add(true);if(__ITER<2)console.error(String(e));}
 if(steady)sleep(12+Math.random()*6);
}
export function handleSummary(data){
 const out={duration:data.state.testRunDurationMs};
 for(const k of [...names.map(n=>n+'_ms'),'orders_saved','workflow_failed','accepted','http_req_failed','http_reqs'])out[k]=data.metrics[k]?.values;
 return {stdout:JSON.stringify(out)+'\n',['load/private/'+__ENV.RUN+'.json']:JSON.stringify(out)};
}
