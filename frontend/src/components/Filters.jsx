export const NO_FILTERS = { regulator: '', year_from: '', year_to: '' }

export default function Filters({ documents, value, onChange }) {
  const years = [...new Set(documents.map((document) => document.year))].sort()
  const regulators = [...new Set(documents.map((document) => document.regulator))].sort()
  const isFiltered = Object.values(value).some((item) => item !== '')

  const setYear = (name) => (event) =>
    onChange({ ...value, [name]: event.target.value && Number(event.target.value) })

  return (
    <div className="filters">
      <select
        aria-label="Regulator"
        className={value.regulator && 'active'}
        value={value.regulator}
        onChange={(event) => onChange({ ...value, regulator: event.target.value })}
      >
        <option value="">All regulators</option>
        {regulators.map((regulator) => (
          <option key={regulator} value={regulator}>
            {regulator} only
          </option>
        ))}
      </select>
      <select
        aria-label="From year"
        className={value.year_from && 'active'}
        value={value.year_from}
        onChange={setYear('year_from')}
      >
        <option value="">From any year</option>
        {years.map((year) => (
          <option
            key={year}
            value={year}
            disabled={value.year_to !== '' && year > value.year_to}
          >
            From {year}
          </option>
        ))}
      </select>
      <select
        aria-label="To year"
        className={value.year_to && 'active'}
        value={value.year_to}
        onChange={setYear('year_to')}
      >
        <option value="">To any year</option>
        {years.map((year) => (
          <option
            key={year}
            value={year}
            disabled={value.year_from !== '' && year < value.year_from}
          >
            To {year}
          </option>
        ))}
      </select>
      {isFiltered && (
        <button type="button" className="link-button" onClick={() => onChange(NO_FILTERS)}>
          Clear
        </button>
      )}
    </div>
  )
}
