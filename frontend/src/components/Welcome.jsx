const EXAMPLES = [
  {
    topic: 'Digital lending',
    question: 'What is the cap on default loss guarantee cover in digital lending?',
  },
  {
    topic: 'KYC',
    question: 'How often must KYC be updated for high-risk customers?',
  },
  {
    topic: 'Basel III',
    question: 'What does the 72.5% output floor apply to?',
  },
  {
    topic: 'Fraud reporting',
    question: 'Within how many days must a bank report a fraud to RBI?',
  },
]

export default function Welcome({ onAsk, children }) {
  return (
    <section className="welcome">
      <h1>What do you need to check?</h1>
      <p>
        Ask about RBI, banking rules or the Basel standards. Answers from the loaded documents show
        the exact clause and page.
      </p>
      <ul className="examples">
        {EXAMPLES.map(({ topic, question }) => (
          <li key={topic}>
            <button type="button" onClick={() => onAsk(question)}>
              <span className="example-topic">{topic}</span>
              {question}
            </button>
          </li>
        ))}
      </ul>
      {children}
    </section>
  )
}
