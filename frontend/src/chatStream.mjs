// A lost response can be replayed with the original request ID.
export async function readTurn(stream, requestId, append) {
  if (!stream) throw new Error('Empty stream');
  const reader = stream.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  try {
    while (true) {
      const {done, value} = await reader.read();
      buffer = (buffer + (value || '')).replaceAll('\r\n', '\n');
      const frames = buffer.split('\n\n');
      buffer = frames.pop();
      if (done && buffer.trim()) frames.push(buffer);
      for (const frame of frames) {
        const lines = frame.split('\n');
        const event = lines.find(line => line.startsWith('event:'))?.slice(6).trim();
        if (!['delta', 'done'].includes(event)) continue;
        const data = JSON.parse(lines.filter(line => line.startsWith('data:'))
          .map(line => line.slice(5).trimStart()).join('\n'));
        if (event === 'delta') {
          if (typeof data !== 'string') throw new Error('Invalid delta');
          append(previous => previous + data);
          continue;
        }
        if (data?.request_id !== requestId || typeof data.answer !== 'string' || !data.answer.trim()
            || !Array.isArray(data.citations) || !['offline','error','refused','missing','ready'].includes(data.status))
          throw new Error('Invalid terminal turn');
        return data;
      }
      if (done) throw new Error('Incomplete stream');
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
