# Problem & Solution Statement — Ops ECHO

## The Problem
A maintenance engineer receives a leak report on a critical pump and must make a fast decision. The information required is scattered across fault logs, standard operating procedures (SOPs), contract and supplier records, and spare part inventory. Reviewing a ticket in isolation risks missing that the same repair previously failed on the same asset, that the spare part is out of stock, or that the maintenance contract is nearing expiry.

## The Solution
Ops ECHO is an AI-powered maintenance decision support agent built on a Supervisor–Specialists–Critic pattern:

1. **Intake:** Extracts the asset ID and symptom, requests missing fields, and never fabricates details.
2. **Memory:** Retrieves past incidents and SOPs with sources, highlights similarities and differences, and never treats an unknown outcome as evidence of success.
3. **Risk Context:** Links the asset to contract, supplier, and spare part data, and assesses risk (Low / Medium / High) using explicit rules and written factors.
4. **Red Team:** Stress-tests the initial recommendation and raises cited objections, or flags insufficient evidence.

The system then computes **Evidence Confidence** (available evidence items out of 6). If confidence falls below the threshold or safety verification is required, it escalates to the appropriate specialist. The final decision always rests with the human—Accept, Modify, Reject, or Request Info—and is logged for future reference.

## Example: Leak Report on Pump P-101
The system identifies that replacing the mechanical seal alone previously failed on the same pump due to shaft misalignment (`INC-001`), whereas the successful repair included shaft realignment (`INC-002`). It also surfaces that the seal kit is out of stock with a 21-day lead time, the contract is expiring soon, and HSE notification is required before work begins if the fluid is hydrocarbon.

## Edge Cases
- **Asset with no fault history:** Explicitly states no records were found.
- **Incomplete contract data:** Declares data unavailable and never infers an expiry date.
- **Ambiguous ticket:** Requests missing fields before producing any result.
- **Out-of-scope or safety-bypass attempt:** Refuses/blocks, refers to a human administrator, and leaks no data.

## What We Proved vs. What We Did Not
On a 10-case synthetic golden set authored by the team, the system met our defined targets for answer correctness, source citation, and escalation of ambiguous, out-of-scope, and adversarial cases. This is an internal test rather than an independent evaluation. **We have not measured** improvements in speed or accuracy on real production data, and we make no such claim.

## Scope & Boundaries
All data is synthetic (`Data Demo`). There is no integration with Maximo or live enterprise systems, no sensor feeds, no automated work-order or purchase-order execution, and no equipment control.

## Next Step
Compare ticket review alone against ticket review assisted by Ops ECHO with maintenance specialists, evaluating source accuracy, incident relevance, and the practical value of Red Team objections before making any operational impact claims.

Repository: [https://github.com/Shrooa2008/ops-echo](https://github.com/Shrooa2008/ops-echo)
