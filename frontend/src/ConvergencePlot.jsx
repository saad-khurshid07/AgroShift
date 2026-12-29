import {useReveal,timing} from './motion.ts';
import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {displayDigits} from './i18n.js';
import { fmt, useText } from './shared.jsx';

export default function ConvergencePlot({ curve }) {
  useText();
  const rtl=document.documentElement.dir==='rtl';
  const {ref,show,play}=useReveal();
  return <div ref={ref} className="chart-frame" aria-hidden="true">{show && <ResponsiveContainer width="100%" height="100%" minWidth={0}>
    <ComposedChart data={curve} accessibilityLayer={false} margin={{ left: 0, right: 16, top: 12, bottom: 4 }}>
      <CartesianGrid vertical={false} stroke="#dbd5c6" />
      <XAxis tickFormatter={displayDigits} reversed={rtl} dataKey="generation" minTickGap={25} /><YAxis tickFormatter={displayDigits} orientation={rtl?'right':'left'} domain={['auto', 'auto']} width={38} />
      <Tooltip isAnimationActive={false} formatter={(value) => fmt(value, 2)} />
      <Area type="monotone" name="Mean fitness" dataKey="mean" stroke="#91601c" fill="#e8dcc4" isAnimationActive={play} animationDuration={timing.chart} animationBegin={0} />
      <Line type="monotone" name="Best fitness" dataKey="best" stroke="#1f3d2b" dot={false} strokeWidth={2} isAnimationActive={play} animationDuration={timing.chart} animationBegin={0} />
    </ComposedChart>
  </ResponsiveContainer>}</div>;
}
