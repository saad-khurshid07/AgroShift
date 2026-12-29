import {languages,tag,badge,translateKey} from './i18n.js';
import LiquidGlass from './LiquidGlass.jsx';
import { useContext, useState } from 'react';
import { ArrowRight, Eye, EyeOff, Leaf } from 'lucide-react';
import { api } from './api.js';
import { Brand, Language, Notice, useText } from './shared.jsx';

const credit = 'https://commons.wikimedia.org/wiki/File:Wheat_fields,_Ahmedpur_East_,_Pakistan.jpg';
export function LanguageToggle() {
  const { locale, setLocale } = useContext(Language);
  return <LocalePicker locale={locale} setLocale={setLocale}/>;
}
export function LocalePicker({locale,setLocale}){
 return <div className="language-switch">
  <select aria-label={translateKey(locale,'Language')} value={locale} onChange={e=>setLocale(e.target.value)}>
   {Object.entries(languages).map(([code,[name]])=><option key={code} lang={tag(code)} value={code}>{name}{code!==locale && code!=='en'?' · '+badge(code):''}</option>)}
  </select>
  {locale!=='en'&&<small lang="en" dir="ltr">{badge(locale)}</small>}
 </div>;
}
export default function Auth({ onLogin }) {
  const t = useText();
  const { locale } = useContext(Language);
  const [signup, setSignup] = useState(false);
  const [visible, setVisible] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const submit = async (event) => {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setError('');
    setPending(true);
    try {
      onLogin(await api(signup ? '/auth/signup' : '/auth/login', { method: 'POST', body }));
    } catch (err) {
      setError(err.message === 'invalid_credentials' ? 'Check your email and password.' : err.message);
    } finally { setPending(false); }
  };
  return <main className="auth-layout">
    <section className="auth-landscape" aria-label="Wheat fields in Ahmedpur East, Pakistan">
      <img src="/ahmedpur-wheat.webp" alt="" fetchPriority="high" width="1280" height="829" />
      <div className="auth-landscape-content"><Brand /><div><small className="eyebrow">{t("Four years · Eight seasons")}</small>
        <h1>{t('A rotation for your field.')}</h1>
        <p>{t('Compare four-year crop plans with two decades of climate evidence.')}</p><ul className="choices">{["Current","Water-saving","Soil-building"].map(k=><li key={k}>{t(k)}</li>)}</ul>
      </div><a className="photo-credit" href={credit}>Ahmedpur East · Malik.xayn · CC BY-SA 4.0</a></div>
    </section>
    <section className="auth-right">
      <div className="auth-top"><LanguageToggle />
        </div>
      <LiquidGlass as="form" className="auth-card panel stack" onSubmit={submit}>
        <Leaf className="auth-symbol" size={30} aria-hidden="true" />
        <h2>{t(signup ? 'Create your account' : 'Sign in')}</h2>
        <label>{t('Email')}<input name="email" type="email" required autoComplete="email" dir="ltr" /></label>
        <label>{t('Password')}<span className="password-wrap">
          <input name="password" type={visible ? 'text' : 'password'} minLength={signup ? 8 : undefined}
            required autoComplete={signup ? 'new-password' : 'current-password'} />
          <button type="button" className="icon-button" aria-label={t(visible ? 'Hide password' : 'Show password')}
            aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={19} /> : <Eye size={19} />}</button>
        </span></label>
        <div className="validation"><Notice tone="error">{error}</Notice>{!error && signup && <small>{t('Use at least eight characters.')}</small>}</div>
        <button aria-busy={pending} disabled={pending}>{t(pending ? 'Working…' : signup ? 'Create account' : 'Sign in')}<ArrowRight size={18} aria-hidden="true" /></button>
        <button className="quiet" type="button" onClick={() => { setSignup(!signup); setError(''); }}>
          {t(signup ? 'Use an existing account' : 'Create an account')}</button>
      </LiquidGlass>
    </section>
  </main>;
}
