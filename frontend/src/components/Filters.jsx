export default function Filters({ documents, value, onChange }) {
  const years = [...new Set(documents.map((document) => document.year))].sort()
  const regulators = [...new Set(documents.map((document) => document.regulator))].sort()
  const isFiltered = Object.values(value).some((item) => item !== '')

  const setYear = (name) => (event) =>
    onChange({ ...value, [name]: event.target.value && Number(event.target.value) })

  return (
    <div className="filters">
      <label>
        Regulator
        <select
          value={value.regulator}
          onChange={(event) => onChange({ ...value, regulator: event.target.value })}
        >
          <option value="">All</option>
          {regulators.map((regulator) => (
            <option key={regulator}>{regulator}</option>
          ))}
        </select>
      </label>
      <label>
        From
        <select value={value.year_from} onChange={setYear('year_from')}>
          <option value="">Any year</option>
          {years.map((year) => (
            <option key={year} disabled={value.year_to !== '' && year > value.year_to}>
              {year}
            </option>
          ))}
        </select>
      </label>
      <label>
        To
        <select value={value.year_to} onChange={setYear('year_to')}>
          <option value="">Any year</option>
          {years.map((year) => (
            <option key={year} disabled={value.year_from !== '' && year < value.year_from}>
              {year}
            </option>
          ))}
        </select>
      </label>
      {isFiltered && (
        <button
          type="button"
          className="link-button"
          onClick={() => onChange({ regulator: '', year_from: '', year_to: '' })}
        >
          Clear filters
        </button>
      )}
    </div>
  )
}
