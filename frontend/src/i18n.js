import i18next from 'i18next';
export const languages = {
 en:['English','en-US'], ur:['اردو','ur-PK'], pa:['پنجابی','pa-Arab-PK'], sd:['سنڌي','sd-PK'],
 ps:['پښتو','ps-PK'], skr:['سرائیکی','skr-PK'], bal:['بلوچی','bal-PK']
};
export const tag = code => code==='pa'?'pa-Arab':code;
export const badge = code => code==='en'?'': ['skr','bal'].includes(code)?'Draft · Beta/limited':'Draft translation';
const files=import.meta.glob('./locales/*.json',{eager:true,import:'default'});
const terms=import.meta.glob('./locales/glossary/*.json',{eager:true,import:'default'});
const resources=Object.fromEntries(Object.keys(languages).map(code=>[code,{
 ...files['./locales/'+code+'.json'], glossary:terms['./locales/glossary/'+code+'.json']
}]));
const index=new Map(Object.entries(resources.en).flatMap(([ns,entries])=>Object.keys(entries).map(k=>[k,ns])));
const translator=i18next.createInstance();
translator.init({resources,lng:'en',fallbackLng:'en',ns:Object.keys(resources.en),defaultNS:'common',
 keySeparator:false,nsSeparator:false,initAsync:false,returnEmptyString:false,interpolation:{escapeValue:false}});
export function translateKey(lng,key){
 const ns=index.get(key);
 return ns?translator.t(key,{lng,ns}):key;
}
export const numbering=()=>localStorage.getItem('agroshift-digits')==='arabext'?'arabext':'latn';
export const displayDigits=value=>numbering()==='arabext'?String(value).replace(/[0-9]/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]):value;
