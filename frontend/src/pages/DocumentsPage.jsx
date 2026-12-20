import RegulatorTag from '../components/RegulatorTag.jsx'

const formatNumber = (value) => value.toLocaleString('en-IN')

export default function DocumentsPage({ documents, error }) {
  return (
    <main className="documents">
      <h1>Loaded documents</h1>
      {error && <p role="alert">{error}</p>}
      {!error && !documents && <p>Loading documents…</p>}
      {documents?.length === 0 && (
        <p>
          No documents yet. Add PDFs to <code>data/raw</code> and run the ingestion script.
        </p>
      )}
      {documents?.length > 0 && <DocumentTable documents={documents} />}
    </main>
  )
}

function DocumentTable({ documents }) {
  const total = (name) => formatNumber(documents.reduce((sum, item) => sum + item[name], 0))

  return (
    <>
      <p className="summary">
        {documents.length} documents, {total('page_count')} pages, {total('chunk_count')} searchable
        sections
      </p>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Title</th>
              <th scope="col">Regulator</th>
              <th scope="col">Year</th>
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
                <td>
                  <RegulatorTag regulator={document.regulator} />
                </td>
                <td>{document.year}</td>
                <td className="numeric">{formatNumber(document.page_count)}</td>
                <td className="numeric">{formatNumber(document.chunk_count)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
