import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
export interface PredictionResponse { prediction: number | string | null; probabilities?:number[]|null; task:string;mode:'demo'|'real';disclaimer:string;threshold?:number }
@Injectable({providedIn:'root'})
export class PredictionService {
  predict(payload:Record<string,string|number>):Observable<PredictionResponse> {
    return new Observable<PredictionResponse>(subscriber=>{
      const controller=new AbortController();
      const timer=window.setTimeout(()=>controller.abort(),15000);
      fetch('/api/predict',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify(payload),
        signal:controller.signal
      }).then(async response=>{
        const data=await response.json();
        if(!response.ok) throw {status:response.status,error:data};
        subscriber.next(data as PredictionResponse);
        subscriber.complete();
      }).catch(error=>{
        if(error.name==='AbortError') subscriber.error({name:'TimeoutError'});
        else subscriber.error(error);
      }).finally(()=>window.clearTimeout(timer));
      return ()=>{window.clearTimeout(timer);controller.abort();};
    });
  }
}
