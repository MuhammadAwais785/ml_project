import { ChangeDetectorRef, Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FEATURES } from './feature-schema';
import { PredictionService, PredictionResponse } from './prediction.service';
@Component({selector:'app-root',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./app.html',styleUrl:'./app.css'})
export class App {
 readonly fields=FEATURES;
 readonly sections=[...new Set(FEATURES.map(f=>f.section))];
 readonly deployedStatic = !['localhost','127.0.0.1'].includes(window.location.hostname);
 values:Record<string,string|number|null>={};loading=false;error='';result:PredictionResponse|null=null;
 private api=inject(PredictionService);
 private changeDetector=inject(ChangeDetectorRef);
 constructor(){
   for(const field of this.fields){
     const yesNoOptions=field.options?.length===2&&field.options.includes('Yes')&&field.options.includes('No');
     this.values[field.name]=yesNoOptions?'Yes':null;
   }
 }
 fieldsIn(section:string){return this.fields.filter(field=>field.section===section);}
 placeholderFor(fieldName:string){
   const placeholders:Record<string,string>={
     Age:'Example: 45',
     Obesity_BMI:'Example: 24.5 (BMI)',
     'Hemoglobin ':'Example: 13.5 g/dL',
     CEA_Level:'Example: 2.5 ng/mL',
     'serum Albumin':'Example: 4.0 g/dL'
   };
   return placeholders[fieldName] ?? 'Select an option';
 }
 hintFor(fieldName:string){
   const hints:Record<string,string>={
     Age:'Enter age in years.',
     Obesity_BMI:'Enter BMI value.',
     'Hemoglobin ':'Enter hemoglobin level from the lab report.',
     CEA_Level:'Enter CEA level from the lab report.',
     'serum Albumin':'Enter serum albumin level from the lab report.'
   };
   return hints[fieldName] ?? '';
 }
 predictionLabel(prediction:PredictionResponse['prediction']){
   return Number(prediction) === 1 ? 'POSITIVE (higher-risk finding)' : 'NEGATIVE (lower-risk finding)';
 }
 probabilityPercent(probability:number){
   return `${(probability * 100).toFixed(1)}%`;
 }
 submit(){
   this.error='';this.result=null;
   if(this.deployedStatic){this.error='Static Pages demonstration: run Angular + the PHP API locally.';return;}
   const payload:Record<string,string|number>={};
   for(const f of this.fields){let value=this.values[f.name];
     if(value===null||value===''){this.error=`Please complete ${f.label}`;return;}
     if(f.kind==='number') {const number=Number(value);if(!Number.isFinite(number)){this.error=`Invalid number: ${f.label}`;return;}payload[f.name]=number;}
     else payload[f.name]=String(value);
   }
   this.loading=true;
   this.api.predict(payload).subscribe({
     next:response=>{this.result=response;this.loading=false;this.changeDetector.detectChanges();},
     error:err=>{
       const message=err.name==='TimeoutError'
         ? 'API response timed out. Make sure the PHP API is running on http://127.0.0.1:8000.'
         : `API error ${err.status||''}: ${err.error?.error||err.message||'Unable to connect'}`;
       this.error=message;this.loading=false;this.changeDetector.detectChanges();
     },
     complete:()=>{this.loading=false;this.changeDetector.detectChanges();}
   });
 }
}
