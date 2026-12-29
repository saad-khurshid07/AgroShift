// Android SeasonPosition uses October–March. Climate aggregation has its own periods.
export const seasonAt = month => month <= 3 || month >= 10 ? 'Rabi' : 'Kharif';

export function calendarAt(crop, month) {
  const length = (crop.harvest_month - crop.sow_month + 12) % 12 || 12;
  const offset = (month - crop.sow_month + 12) % 12;
  const stage = offset < length ? crop.stages.filter(s =>
    s.start_month_offset <= offset && s.end_month_offset > offset)
    .sort((a,b) => b.hazards.length - a.hazards.length)[0] : null;
  const at = n => (crop.sow_month - 1 + n) % 12 + 1;
  return {
    key: stage?.key ?? (offset === length ? 'harvest' : null),
    start: stage ? at(stage.start_month_offset) : month,
    end: stage ? at(stage.end_month_offset - 1) : month,
    offset, length, at
  };
}
