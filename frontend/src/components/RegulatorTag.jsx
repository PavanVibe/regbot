export default function RegulatorTag({ regulator }) {
  return <span className={`regulator regulator-${regulator.toLowerCase()}`}>{regulator}</span>
}
