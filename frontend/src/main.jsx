import LiquidGlass from './LiquidGlass.jsx';
import { AnimatePresence, MotionConfig, motion } from 'motion/react';
import { routeMotion, springSnappy, useRouteScroll, useStill } from './motion.ts';
import { Confirm, Handle } from './Feedback.jsx';
import { lazy, StrictMode, Suspense, useContext, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Bell, BookOpen, CircleHelp, CloudSun, FlaskConical, LayoutDashboard, ListTree,
  NotebookPen, Store, MessageCircle, MapPin, Search, Settings, Waves } from 'lucide-react';
import { api } from './api.js';
import Auth, { LanguageToggle } from './Auth.jsx';
import { disablePush } from './push.js';
import { Language, Loading, Notice, Work, human, useResource, useText } from './shared.jsx';
import './styles.css';
import './motion.css';
import './pages.css';
import Navigation from './Navigation.jsx';
import './navigation.css';
import './typography.css';
import './languages.css';
import './surface-tokens.css';
import {tag,languages,numbering} from './i18n.js';

const Dashboard = lazy(() => import('./screens/Dashboard.jsx'));
const Fields = lazy(() => import('./screens/Fields.jsx'));
const Planner = lazy(() => import('./screens/Planner.jsx'));
const Studio = lazy(() => import('./screens/Studio.jsx'));
const Guide = lazy(() => import('./screens/Guide.jsx'));
const WhatIf = lazy(() => import('./screens/WhatIf.jsx'));
const Alerts = lazy(() => import('./screens/Alerts.jsx'));
const Water = lazy(() => import('./screens/Water.jsx'));
const Support = lazy(() => import('./screens/Support.jsx'));
const Chat = lazy(() => import('./screens/Chat.jsx'));
const Ledger = lazy(() => import('./screens/Ledger.jsx'));
const ROUTES = {

  dashboard: ['Dashboard', LayoutDashboard, Dashboard], fields: ['Field setup', MapPin, Fields],
  planner: ['Rotation planner', ListTree, Planner], studio: ['Plan Studio', FlaskConical, Studio],
  guide: ['Crop guide', BookOpen, Guide], whatif: ['What-If', CloudSun, WhatIf],
  alerts: ['Alerts', Bell, Alerts], water: ['Water and canal', Waves, Water],
  records: ['Records', NotebookPen, Ledger], market: ['Market', Store, Ledger],
  chat: ['Field assistant', MessageCircle, Chat],
  help: ['Help', CircleHelp, Support], settings: ['Settings', Settings, Support],
};
function route() {
  const [key, query] = location.hash.slice(1).split('?');
  return { key: Object.hasOwn(ROUTES, key) ? key : 'dashboard', query: new URLSearchParams(query) };
}

function SearchBox({ selectFarm }) {
  const t = useText();
  const [open, setOpen] = useState(false);
  const [term, setTerm] = useState('');
  const dialog = useRef(null);
  const [query, setQuery] = useState('');
  const results = useResource(query ? '/search?q=' + encodeURIComponent(query) : null);
  const navigation = query ? Object.entries(ROUTES).filter(([, [label]]) => t(label).toLowerCase().includes(query.toLowerCase())) : [];
  function show() { setOpen(true); dialog.current.showModal(); }
  function close() { dialog.current.close(); setOpen(false); }
  return <>
    <button className="toolbar-button" onClick={show}><Search size={18} aria-hidden="true" />{t('Search')}</button>
    <LiquidGlass as="dialog" level={3} ref={dialog} className="search-dialog panel" aria-labelledby="search-title" onClose={() => setOpen(false)}>
      <Handle close={close}/><div className="section-head"><h2 id="search-title">{t('Search')}</h2><button className="quiet" onClick={close}>{t('Close')}</button></div>
      {open && <form className="inline" onSubmit={(event) => { event.preventDefault(); setQuery(term.trim()); }}>
        <input autoFocus aria-label={t('Search')} placeholder={t('Fields, crops, or pages')} minLength={2}
          value={term} onChange={(event) => setTerm(event.target.value)} required />
        <button>{t('Search')}</button>
      </form>}
      <Notice tone="error">{results.error}</Notice>
      {results.loading && <Loading />}
      <ul className="search-results">
        {navigation.map(([key, [label]]) => <li key={key}><a href={'#' + key} onClick={close}>{t(label)}</a></li>)}
        {results.data?.results.map((item) => <li key={item.kind + item.id}><a href={item.kind === 'crop' ?
          '#guide?crop=' + item.id : '#fields'} onClick={() => {
          if (item.kind === 'field') { selectFarm(item.farm, item.id); }
          if (item.kind === 'farm') selectFarm(item.id);
          close();
        }}>{human(item.label)} <small>{t(human(item.kind))}</small></a></li>)}
        {results.data && !results.data.results.length && !navigation.length && <li>{t('No results')}</li>}
      </ul>
    </LiquidGlass>
  </>;
}

function Workspace({ user, onLogout }) {
  const t = useText();
  const { locale } = useContext(Language);
  const [active, setActive] = useState(route);
  const still = useStill();
  useRouteScroll(active.key+'?'+active.query);
  const sign = locale === 'en' ? 1 : -1;
  const [chosen, setChosen] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem('agroshift-selection-' + user.id)) || {}; }
    catch { return {}; }
  });
  const [toast, setToast] = useState('');
  const [error, setError] = useState('');
  const farms = useResource('/farms');
  const farm = farms.data?.find((item) => item.id === chosen.farm) || farms.data?.[0] || null;
  const fields = useResource(farm ? '/farms/' + farm.id + '/fields' : null);
  const field = fields.data?.find((item) => item.id === chosen.field) || fields.data?.[0] || null;
  const primary = useRef(null);
  const [label, , Screen] = ROUTES[active.key];
  useEffect(() => {
    const change = () => { setActive(route()); };
    window.addEventListener('hashchange', change);
    return () => window.removeEventListener('hashchange', change);
  }, []);
  const title = t(label);
  useEffect(() => {
    document.title = title + ' · AgroShift';
    return () => { document.title = 'AgroShift'; };
  }, [title]);
  useEffect(() => { primary.current?.focus({ preventScroll: true }); }, [active.key]);
  useEffect(() => {
    sessionStorage.setItem('agroshift-selection-' + user.id, JSON.stringify(chosen));
  }, [chosen, user.id]);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(''), 4500);
    return () => clearTimeout(timer);
  }, [toast]);
  const selectFarm = (id, fieldId) => setChosen({ farm: id, field: fieldId || '' });
  const selectField = (id) => setChosen({ farm: farm?.id, field: id });
  async function signOut() {
    try {
      await disablePush(user.id).catch(() => {});
      await api('/auth/logout', { method: 'POST' });
      onLogout();
    }
    catch (err) { setError(err.message); }
  }
  return <Work.Provider value={{ screen:active.key, user, farm, field, farms, fields, selectFarm, selectField, toast: setToast }}>
    <a className="skip" href="#main-content" onClick={(event) => { event.preventDefault(); primary.current?.focus(); }}>
      {t('Skip to content')}</a>
    <div className="workspace-shell">
      <div className="work-area">
        <LiquidGlass as="header" level={2} className="toolbar">
          <Navigation routes={ROUTES} active={active.key} signOut={signOut} sign={sign}/>
          <div className="context-pickers">
            <label><span>{t('Farm')}</span><select aria-label={t('Farm')} value={farm?.id || ''}
              onChange={(event) => selectFarm(event.target.value)}>
              {!farm && <option value="">—</option>}{farms.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select></label>
            <label><span>{t('Field')}</span><select aria-label={t('Field')} value={field?.id || ''}
              onChange={(event) => selectField(event.target.value)}>
              {!field && <option value="">{t('Choose a field')}</option>}
              {fields.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select></label>
          </div>
          <SearchBox selectFarm={selectFarm} />{active.key!=='chat'&& <a className="chat-link" href="#chat" aria-label={t('Field assistant')}><MessageCircle size={19}/></a>}
          <div className="locale-tools"><LanguageToggle /></div>
        </LiquidGlass>
        <main ref={primary} id="main-content" aria-label={t(label)} tabIndex={-1} className="page">
          <Notice tone="error">{error || farms.error || fields.error}</Notice>
          <Suspense fallback={<Loading />}>
            <AnimatePresence mode="wait"><motion.div {...routeMotion(sign,still)} exit={still?undefined:{opacity:0,x:-sign*8,transition:{duration:.12}}} key={[active.key,field?.id,field?.latitude,field?.longitude].join(':')} data-route={active.key} className="route-view">
              <Screen screen={active.key} query={active.query} label={label} />
            </motion.div></AnimatePresence>
          </Suspense>
        </main>
      </div>
    </div>
    {active.key!=='chat' && <motion.a className="chat-orb" href="#chat" aria-label={t('Field assistant')}
      whileHover={still?undefined:{scaleX:1.09,scaleY:.95}} whileTap={still?undefined:{scaleX:.91,scaleY:1.1}} transition={springSnappy}><MessageCircle/></motion.a>}
    {toast && <LiquidGlass as="div" level={3} className="toast" role="status"><Confirm key={toast}>{toast}</Confirm></LiquidGlass>}
  </Work.Provider>;
}

const PublicReport=lazy(()=>import('./screens/Intelligence.jsx').then(m=>({default:m.PublicReport})));
function Root(){
  const [hash,setHash]=useState(location.hash);
  useEffect(()=>{
    const change=()=>setHash(location.hash);
    window.addEventListener('hashchange',change);
    return ()=>window.removeEventListener('hashchange',change);
  },[]);
  return hash.startsWith('#shared/')?<Suspense fallback={<Loading/>}><PublicReport key={hash}/></Suspense>:<App/>;
}
function App() {
  const [user, setUser] = useState(undefined);
  const [error, setError] = useState('');
  const [languageSaved, saved] = useState(false);
  const explicit=useRef(false);
  const [digits,changeDigits]=useState(numbering);
  function setDigits(mode){localStorage.setItem('agroshift-digits',mode); changeDigits(mode)}
  const [locale, changeLocale] = useState(() => {
    const code=localStorage.getItem('agroshift-locale');
    return Object.hasOwn(languages,code)?code:'en';
  });
  function direction(value){
    document.documentElement.lang=tag(value);
    document.documentElement.dir=value==='en'?'ltr':'rtl';
  }
  function setLocale(value, persistAccount = true) {
    if(!user && persistAccount)explicit.current=true;
    direction(value);
    changeLocale(value);
    localStorage.setItem('agroshift-locale', value);
    if (persistAccount && user) {
      saved(false);
      api('/auth/me', {method:'PATCH',body:{locale:value}}).then(()=>saved(true)).catch(err=>setError(err.message));
    }
  }
  useEffect(() => {
    direction(locale);
  }, [locale]);
  useEffect(() => {
    const controller = new AbortController();
    api('/auth/me', { signal: controller.signal }).then((profile) => { setUser(profile); setLocale(profile.locale, false); })
      .catch((err) => {
        if (controller.signal.aborted) return;
        if (![401, 403].includes(err.status)) setError(err.message);
        setUser(null);
      });
    return () => controller.abort();
  }, []);
  function logIn(profile) {
    setError('');
    setUser(profile);
    const selected=explicit.current;
    explicit.current=false;
    if(!selected)setLocale(profile.locale,false);
    else if (profile.locale !== locale) api('/auth/me', { method: 'PATCH', body: { locale } }).catch((err) => setError(err.message));
  }
  return <Language.Provider value={{ locale, setLocale, digits, setDigits, languageSaved }}>
    {error && <Notice tone="error">{error}</Notice>}
    {user === undefined ? <Loading /> : user ? <Workspace user={user} onLogout={() => { setUser(null); setError(''); }} /> :
      <Auth onLogin={logIn} />}
  </Language.Provider>;
}

createRoot(document.getElementById('root')).render(<StrictMode><MotionConfig reducedMotion="user"><Root /></MotionConfig></StrictMode>);
