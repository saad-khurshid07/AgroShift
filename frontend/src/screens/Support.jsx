import LiquidGlass from '../LiquidGlass.jsx';
import {Confirm} from '../Feedback.jsx';
import { useContext } from 'react';
import { LanguageToggle } from '../Auth.jsx';
import { Expert, Header, Language, useText, useWork } from '../shared.jsx';

export default function Support({ screen }) {
  const t = useText();
  const { locale, digits, setDigits, languageSaved } = useContext(Language);
  const { user, farm, field } = useWork();
  if (screen === 'settings') return <div className="stack">
    <Header title={t('Settings')} />
    <LiquidGlass as="section" level={2} className="panel stack"><h2>{t('Language')}</h2><LanguageToggle />
      {locale !== 'en' && <p lang="en" dir="ltr">Machine draft awaiting native review. Missing translations appear in English.</p>}
      <label>123 / ۱۲۳<select aria-label="Display digits" value={digits} onChange={e=>setDigits(e.target.value)}><option value="latn">0123456789</option><option value="arabext">۰۱۲۳۴۵۶۷۸۹</option></select></label>
      {languageSaved && <p role="status"><Confirm>{t("Saved")}</Confirm></p>}</LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack"><h2>{t("Field setup")}</h2><p className="muted" dir="ltr">{user.email}</p>
      <a className="text-link" href="#fields"><bdi>{farm?.name||t('Farm')}</bdi> · <bdi>{field?.name||t('Choose a field')}</bdi></a></LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack"><h2>{t('Browser reminders')}</h2><p>{t(typeof Notification==='undefined'?'Unavailable':Notification.permission==='granted'?'Allowed':Notification.permission==='denied'?'Blocked':'Ask first')}</p>
      <a className="text-link" href="#water">{t('Water and canal')} · {t('Browser reminders')}</a></LiquidGlass>
  </div>;
  return <div className="stack">
    <Header title={t('Help')} />
    <div className="task-links">{[['fields','Field setup'],['planner','Compare rotations'],['water','Water and canal'],['chat','Field assistant']].map(([key,name])=><a className="button quiet" href={'#'+key} key={key}>{t(name)}</a>)}</div>
    <LiquidGlass as="section" level={2} className="panel stack support-copy">
      <h2>{t('Compare rotations')}</h2>
      <ol>
        <li><a href="#fields">{t('Field setup')}</a> · {t('Choose a farm and save your location using the map or coordinates.')}</li>
        <li><a href="#dashboard">{t('Dashboard')}</a> · {t('Retrieve the 20-year climate history.')}</li>
        <li><a href="#planner">{t('Rotation planner')}</a> · {t('Set eight water tiers and a cycle cap. Compare the three plans and open How this works.')}</li>
      </ol>
      <details open><summary>{t('Read the evidence')}</summary>
      <p>{t('NASA POWER describes past seasons. Open-Meteo supplies forecasts. SoilGrids estimates soil properties. Drought is historical and What-If is a scenario.')}</p>
      <p>{t('Water tiers screen crop demand. Check local conditions before using an irrigation estimate.')}</p>
      <p>{t('A dash on the heatmap means insufficient data. Download the English report beside the heatmap.')}</p>
      </details><details><summary>{t('Keep a field journal')}</summary>
      <p><a href="#records">{t('Records')}</a> · {t('Enter actual sales and costs to calculate profit. Manual Market prices stay separate.')}</p>
      <p><a href="#chat">{t('Field assistant')}</a> · {t('Choose a reply language and plan. Check the citations before acting.')}</p>
      </details><h2>{t('Photograph')}</h2>
      <p lang="en" dir="ltr"><a href="https://commons.wikimedia.org/wiki/File:Wheat_fields,_Ahmedpur_East_,_Pakistan.jpg">Ahmedpur East wheat fields · Malik.xayn</a> · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Cropped and tinted in the interface.</p>
    </LiquidGlass><Expert />
  </div>;
}
