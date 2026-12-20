import RegulatorTag from '../components/RegulatorTag.jsx'

const REGULATOR_NAMES = {
  RBI: 'Reserve Bank of India',
  BIS: 'Basel Committee on Banking Supervision',
}

const formatNumber = (value) => value.toLocaleString('en-IN')

export default function DocumentsPage({ documents, error }) {
  return (
    <main className="documents">
      <div className="documents-content">
        <h1>Loaded documents</h1>
        {error && <p role="alert">{error}</p>}
        {!error && !documents && <p>Loading documents…</p>}
        {documents?.length === 0 && (
          <p>
            No documents yet. Add PDFs to <code>data/raw</code> and run the ingestion script.
          </p>
        )}
        {documents?.length > 0 && <DocumentGroups documents={documents} />}
      </div>
    </main>
  )
}

function DocumentGroups({ documents }) {
  const total = (name) => formatNumber(documents.reduce((sum, item) => sum + item[name], 0))

  return (
    <>
      <p className="summary">
        Answers come only from these {documents.length} documents: {total('page_count')} pages,
        split into {total('chunk_count')} searchable sections.
      </p>
      {Object.entries(REGULATOR_NAMES).map(([regulator, name]) => {
        const group = documents.filter((document) => document.regulator === regulator)
        return (
          group.length > 0 && (
            <DocumentTable key={regulator} regulator={regulator} name={name} documents={group} />
          )
        )
      })}
    </>
  )
}

function DocumentTable({ regulator, name, documents }) {
  return (
    <section className="document-group">
      <h2>
        {name} <RegulatorTag regulator={regulator} />
      </h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Title</th>
              <th scope="col" className="numeric">
                Year
              </th>
              <th scope="col" className="numeric">
                Pages
              </th>
              <th scope="col" className="numeric">
                Sections
              </th>
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.id}>
                <th scope="row">{document.title}</th>
                <td className="numeric">{document.year}</td>
                <td className="numeric">{formatNumber(document.page_count)}</td>
                <td className="numeric">{formatNumber(document.chunk_count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
