import { useContext, useEffect, useRef, useState } from 'react';
import { Copy, Mic, Send, Volume2 } from 'lucide-react';
import { api } from '../api.js';
import { EmptyField, Expert, Header, Language, Loading, Notice, useResource, useText, useWork, variantName } from '../shared.jsx';
import './chat.css';
import LiquidGlass from '../LiquidGlass.jsx';

import {languages,tag,badge} from '../i18n.js';
import {readTurn} from '../chatStream.mjs';
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

export default function Chat() {
  const { field } = useWork();
  return field ? <Assistant key={field.id} field={field} /> : <EmptyField />;
}

function Assistant({ field }) {
  const t = useText();
  const { locale } = useContext(Language);
  const path = '/fields/' + field.id + '/conversations';
  const threads = useResource(path);
  const [id, setId] = useState('');
  const [variant, setVariant] = useState('current');
  const [lang, setLang] = useState(locale);
  useEffect(()=>setLang(locale),[locale]);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [partial, setPartial] = useState('');
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(null);
  const [notice, setNotice] = useState('');
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(null);
  const active = useRef(null);
  const voice = useRef(null);
  const log = useRef(null);
  useEffect(() => () => {
    active.current?.abort();
    voice.current?.abort();
    window.speechSynthesis?.cancel();
  }, []);
  useEffect(() => { log.current.scrollTop = log.current.scrollHeight; }, [messages, partial]);

  async function action(fn) {
    active.current = new AbortController();
    setBusy(true);
    setNotice('');
    try { await fn(active.current.signal); }
    catch (error) { if (error.name !== 'AbortError') setNotice(error.message); }
    finally { setBusy(false); setPartial(''); }
  }
  function open(next) {
    setRetry(null);
    window.speechSynthesis?.cancel();
    setSpeaking(null);
    action(async signal => {
      const data = next ? await api('/conversations/' + next, { signal }) : null;
      setId(next);
      setVariant(data?.variant || 'current');
      setMessages(data?.messages || []);
      setLang(locale);
      setQuestion('');
    });
  }
  function remove() {
    if (!window.confirm(t('Delete this conversation?'))) return;
    action(async signal => {
      await api('/conversations/' + id, { method: 'DELETE', signal });
      window.speechSynthesis?.cancel();
      setRetry(null); setId(''); setMessages([]); setQuestion(''); threads.reload();
    });
  }
  function submit(turn) {
    if (!turn.text || busy || listening) return;
    setRetry(null);
    action(async signal => {
      const timeout = AbortSignal.timeout(35000);
      const delivery = AbortSignal.any([signal, timeout]);
      try {
        let next = id;
        if (!next) {
          const created = await api(path, { method: 'POST', body: { variant }, signal: delivery });
          next = created.id;
          setId(next);
          threads.reload();
        }
        const stream = await api('/conversations/' + next + '/messages',
          { method:'POST', body:turn, signal:delivery, stream:true });
        const reply = await readTurn(stream, turn.request_id, setPartial);
        setMessages(previous => [...previous.filter(m => m.request_id !== reply.request_id), reply]);
        setQuestion(current => current.trim() === turn.text ? '' : current);
      } catch (error) {
        if (signal.aborted) return;
        setRetry(turn);
        setNotice(error.status === 429 ? 'Chat limit reached. Try again later.' :
          [401,403].includes(error.status) ? 'Sign in again to continue.' :
          error instanceof TypeError || timeout.aborted ? 'Connection interrupted. Please retry.' :
          'The assistant is temporarily unavailable.');
      }
    });
  }
  function send(event) {
    event.preventDefault();
    const text = question.trim();
    submit(retry?.text === text && retry.language === lang ? retry :
      {text, language:lang, request_id:crypto.randomUUID()});
  }
  function dictate() {
    if (listening) { voice.current?.stop(); return; }
    try {
      const mic = new Recognition();
      voice.current = mic;
      mic.lang = languages[lang][1];
      mic.onresult = e => setQuestion(q => (q + ' ' + e.results[0][0].transcript).trim().slice(0, 600));
      mic.onerror = () => setNotice('Voice input unavailable. Please type.');
      mic.onend = () => setListening(false);
      setListening(true); setNotice(''); mic.start();
    } catch { setListening(false); setNotice('Voice input unavailable. Please type.'); }
  }
  function read(m) {
    const synth = window.speechSynthesis;
    synth.cancel();
    if (speaking === m.id) { setSpeaking(null); return; }
    const speech = new SpeechSynthesisUtterance(m.answer);
    speech.lang = languages[m.language][1];
    speech.onend = () => setSpeaking(null);
    speech.onerror = () => { setSpeaking(null); setNotice('Voice unavailable'); };
    setSpeaking(m.id); synth.speak(speech);
  }
  return <>
    <Header title={t('Field assistant')} subtitle={field.name} />
    {threads.loading && <Loading/>}<div className="chat-layout">
      <LiquidGlass as="aside" className="panel chat-controls"><details open><summary>{t("Conversation")}</summary>
        <label>{t('Conversation')}
          <select disabled={busy || listening} value={id} onChange={e => open(e.target.value)}>
            <option value="">{t('New chat')}</option>
            {threads.data?.map((row, index) => <option value={row.id} key={row.id}>
              {threads.data.length - index} · {t(variantName[row.variant])} · {new Date(row.created).toLocaleString()}
            </option>)}
          </select>
        </label></details>
        <label>{t('Latest baseline plan')}
          <select disabled={busy || !!id} value={variant} onChange={e => setVariant(e.target.value)}>
            {Object.entries(variantName).map(([key, name]) => <option key={key} value={key}>{t(name)}</option>)}
          </select>
        </label>
        <label>{t('Reply language')}
          <select disabled={busy || listening} value={lang} onChange={e => setLang(e.target.value)}>
            {Object.entries(languages).map(([key, [name]]) => <option value={key} key={key}>{name}{key==='en'?'':' · '+badge(key)}</option>)}
          </select>
        </label>
        <small>{t('Gemini receives your question, recent context and field facts. Avoid personal details. Voice input may use a browser service.')}</small>
        {id && <button className="quiet" disabled={busy || listening} onClick={remove}>{t('Delete chat')}</button>}
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel chat-room">
        <div ref={log} className="chat-log" role="log" aria-live="polite" aria-busy={busy} aria-label={t('Conversation')}>
          {!messages.length && !busy && <>
            <h2>{t('Ask about this field')}</h2>
            {['What is my water source?', 'Why did my plan get this score?', 'Are there any forecast alerts?'].map(q =>
              <button className="quiet" disabled={listening} key={q} onClick={() => setQuestion(t(q))}>{t(q)}</button>)}
          </>}
          {messages.map(m => <LiquidGlass as="article" level={1} key={m.id} data-status={m.status}>
            <div className="chat-question"><bdi>{m.question}</bdi></div>
            {['offline','error'].includes(m.status) && <strong className="chat-failure">{t('The assistant is temporarily unavailable.')}</strong>}
            <p lang={tag(m.language)} dir={m.language === 'en' ? 'ltr' : 'rtl'}>{m.answer || t('Pending')}</p>
            {['offline','error'].includes(m.status) && <button type="button" disabled={busy || listening}
              onClick={()=>submit({text:m.question,language:m.language,request_id:crypto.randomUUID()})}>{t('Retry')}</button>}
            {m.citations.map(c => <small key={c.id} dir="auto">{c.id} · {c.source} · {c.confidence} · {c.period}</small>)}
            {m.answer && <div className="inline">
              <button className="quiet" onClick={async () => {
                try { await navigator.clipboard.writeText(m.answer + '\n' + m.citations.map(c => [c.source,c.period,c.confidence].join(' · ')).join('\n')); setNotice('Copied'); }
                catch { setNotice('Copy unavailable'); }
              }}><Copy size={16}/>{t('Copy')}</button>
              <button className="quiet" disabled={!window.speechSynthesis} onClick={() => read(m)}>
                <Volume2 size={16}/>{t(!window.speechSynthesis ? 'Voice unavailable' : speaking === m.id ? 'Stop' : 'Read aloud')}
              </button>
            </div>}
          </LiquidGlass>)}
          {busy && <p dir="auto">{partial || t('Checking field evidence…')}</p>}
        </div>
        <Notice tone={retry?'error':'quiet'}>{t(notice) || threads.error}</Notice>
        {retry && <button type="button" disabled={busy || listening} onClick={()=>submit(retry)}>{t('Retry')}</button>}
        <form onSubmit={send}>
          <label>{t('Your question')}
            <textarea dir="auto" rows="3" maxLength={600} value={question} disabled={busy}
              onChange={e => {setQuestion(e.target.value);if(retry){setRetry(null);setNotice('');}}} required />
          </label>
          <div className="inline">
            <button type="button" className="quiet" disabled={!Recognition || busy} onClick={dictate}>
              <Mic size={16}/>{t(!Recognition ? 'Voice unavailable' : listening ? 'Stop' : 'Dictate')}
            </button>
            <button aria-busy={busy} disabled={!question.trim() || busy || listening}><Send size={16}/>{t('Send')}</button>
          </div>
        </form>
      </LiquidGlass>
    </div>
    <Expert />
  </>;
}
