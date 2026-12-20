# Retrieval evaluation

Run on 20 December 2026 with 30 questions over 15 documents (2634 chunks), retrieving the top 5.

> **30 of 30 questions still need manual review.** They were generated from the documents, so treat these results as provisional.

## Summary

| Method | Right document in top 5 | Right clause in top 5 | Right clause first | Clause MRR |
|---|---|---|---|---|
| Semantic only | 29/30 (97%) | 25/30 (83%) | 16/30 (53%) | 0.65 |
| Hybrid | 29/30 (97%) | 27/30 (90%) | 20/30 (67%) | 0.75 |

## Hybrid results by question

| # | Question | Expected document | Document rank | Clause rank |
|---|---|---|---|---|
| 1 | How often should a bank review the risk category it has given a customer? | RBI 2025 Know Your Customer Directions | 1 | 1 |
| 2 | If I move my bank account to another branch, does my KYC have to be done again? | RBI 2025 Know Your Customer Directions | 1 | 1 |
| 3 | Can a bank raise money by re-pledging the gold its borrowers have pledged? | RBI 2025 Credit Facilities Directions | 1 | 1 |
| 4 | What is the PCFC scheme for exporters meant to achieve? | RBI 2025 Credit Facilities Directions | 1 | miss |
| 5 | For a bank's overseas outsourcing, which rules win if RBI directions and host country guidelines conflict? | RBI 2025 Managing Risks in Outsourcing Directions | 1 | 1 |
| 6 | Who remains responsible for customer complaints about services a bank has outsourced? | RBI 2025 Managing Risks in Outsourcing Directions | 1 | 3 |
| 7 | What happens to interest already booked as income when an advance becomes an NPA? | RBI 2025 Income Recognition and Asset Classification Directions | 1 | 2 |
| 8 | What is the countercyclical provisioning buffer? | RBI 2025 Income Recognition and Asset Classification Directions | 1 | 1 |
| 9 | What risk weight applies to a home loan NPA when specific provisions are between 20 and 50 per cent? | RBI 2025 Capital Adequacy Directions | 1 | 1 |
| 10 | How much capital must a bank hold if it gives implicit support to a securitisation? | RBI 2025 Capital Adequacy Directions | 1 | 1 |
| 11 | What does modified duration measure in RBI's interest rate risk rules? | RBI 2025 Asset Liability Management Directions | 1 | 1 |
| 12 | What must a bank report about the time-specific obligations it settles each day? | RBI 2025 Asset Liability Management Directions | 1 | 1 |
| 13 | Who has to approve a card issuer's credit card policy? | RBI 2025 Credit and Debit Cards Directions | 1 | 1 |
| 14 | What ways must a card issuer offer customers to report a lost or stolen card? | RBI 2025 Credit and Debit Cards Directions | 1 | miss |
| 15 | Which committee oversees the early warning signal framework for loan frauds? | RBI 2026 Fraud Risk Management Directions | 1 | 1 |
| 16 | Who investigates a loan account after it has been red-flagged? | RBI 2026 Fraud Risk Management Directions | 1 | 3 |
| 17 | Which payment transactions need multi factor authentication? | RBI 2026 Digital Payment Security Controls Directions | 1 | 1 |
| 18 | Can payment web pages keep sensitive information in cookies or hidden fields? | RBI 2026 Digital Payment Security Controls Directions | 1 | 1 |
| 19 | Which hedges count towards reducing the CVA capital charge under Basel III? | BIS 2011 Basel III Global Regulatory Framework | miss | miss |
| 20 | Can tax effects reduce the deduction for a shortfall of provisions to expected losses? | BIS 2011 Basel III Global Regulatory Framework | 1 | 1 |
| 21 | In the Basel LCR scenario, what share of inflows from non-financial corporates is assumed to be lent out again? | BIS 2013 Basel III Liquidity Coverage Ratio | 1 | 1 |
| 22 | Why does the Basel Committee expect the LCR to be monitored by currency? | BIS 2013 Basel III Liquidity Coverage Ratio | 1 | 4 |
| 23 | What RSF factor applies to initial margin posted for derivative contracts under the Basel NSFR? | BIS 2014 Basel III Net Stable Funding Ratio | 1 | 1 |
| 24 | What are the two objectives behind the Basel liquidity standards? | BIS 2014 Basel III Net Stable Funding Ratio | 2 | 2 |
| 25 | What risk weight do land acquisition, development and construction exposures get under Basel III? | BIS 2017 Basel III Finalising Post Crisis Reforms | 1 | 2 |
| 26 | What is the minimum haircut floor for corporate bonds with more than 10 years left in an SFT? | BIS 2017 Basel III Finalising Post Crisis Reforms | 1 | 1 |
| 27 | Who owns the quality of risk data inside a bank? | BIS 2013 Risk Data Aggregation and Reporting | 1 | 1 |
| 28 | What can supervisors do when a bank is slow to fix weak risk data aggregation? | BIS 2013 Risk Data Aggregation and Reporting | 1 | 5 |
| 29 | What should a bank plan for in case a critical third party fails? | BIS 2021 Principles for Operational Resilience | 1 | 1 |
| 30 | What should a bank's ICT policy cover according to the operational resilience principles? | BIS 2021 Principles for Operational Resilience | 1 | 1 |

## Clauses hybrid search missed in the top 5

- **What is the PCFC scheme for exporters meant to achieve?** Expected Chapter XV - Export Credit > F. Pre-shipment Credit in Foreign Currency (PCFC) > F.1 General Provisions > Paragraphs 294–295. Top result was Credit Facilities Directions, p. 126.
- **What ways must a card issuer offer customers to report a lost or stolen card?** Expected Chapter VI – General Guidelines for Credit and Debit Cards > A. General Conditions > Paragraphs 69–70. Top result was Credit and Debit Cards Directions, p. 24.
- **Which hedges count towards reducing the CVA capital charge under Basel III?** Expected II. Risk Coverage > A. Counterparty credit risk > Capitalisation of the risk of CVA losses > Paragraph 103. Top result was Basel III Finalising Post Crisis Reforms, p. 114.
