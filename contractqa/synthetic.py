"""Synthetic, self-authored contracts and labelled questions.

Everything here was written for this benchmark. The contracts imitate the
shape of real agreements (numbered clauses, shall/must/may, cross
references, overlapping vocabulary such as payment/termination/notice in
every document) but describe no real parties or deals. Numbers measured
on this set show the pipeline works; they are not an estimate of accuracy
on real contracts.
"""
from __future__ import annotations

from dataclasses import dataclass

SAAS = """\
Software Subscription Agreement between the Supplier and the Client.

1.1 Subscription Grant
The Supplier shall provide the Client with access to the hosted platform
for the subscription term. The Client may use the platform for its
internal business operations only.

1.2 Fees and Invoicing
The Client shall pay the subscription fees annually in advance. The
Supplier must issue each invoice at least thirty days before the renewal
date, and payment is due within thirty days of the invoice date.

1.3 Late Payment Interest
If the Client pays an invoice late, the Supplier may charge interest at
one percent per month on the overdue amount until payment is received.

2.1 Service Availability
The Supplier shall use reasonable efforts to keep the platform available
ninety nine percent of each calendar month, excluding scheduled
maintenance windows announced in advance.

2.2 Support Response Times
The Supplier must respond to critical support tickets within four
business hours and to standard tickets within two business days.

2.3 Data Protection
The Supplier shall encrypt Client data in transit and at rest. The
Supplier must notify the Client of a confirmed personal data breach
within seventy two hours of discovery.

3.1 Termination for Convenience
Either party may terminate this agreement for convenience by giving
sixty days written notice to the other party.

3.2 Termination for Cause
Either party may terminate immediately if the other party commits a
material breach and fails to cure that breach within thirty days of
written notice describing the breach.

3.3 Effect of Termination
On termination the Client shall stop using the platform, subject to
clause 3.4. The Supplier must make Client data available for export for
thirty days after termination.

3.4 Data Export Format
Exported Client data shall be provided in CSV and JSON formats through
the platform export tool at no additional charge.

4.1 Liability Cap
The Supplier total liability under this agreement shall not exceed the
fees paid by the Client in the twelve months before the claim arose.

4.2 Confidentiality
Each party shall keep the other party confidential information secret
and must not disclose it to third parties except to its own advisers.
"""

CONSULTING = """\
Consulting Services Agreement between the Consultant and the Company.

1.1 Scope of Services
The Consultant shall provide data engineering advice and shall deliver a
written architecture report at the end of the engagement.

1.2 Fees and Expenses
The Company shall pay the Consultant a daily rate for each day worked.
The Company must reimburse pre approved travel expenses within fourteen
days of receiving receipts.

1.3 Invoicing Schedule
The Consultant must submit an invoice at the end of each calendar month
listing the days worked and the deliverables completed that month.

2.1 Independent Contractor Status
The Consultant is an independent contractor and shall not represent
itself as an employee or agent of the Company.

2.2 Intellectual Property
All intellectual property in the deliverables shall belong to the
Company once the Consultant has been paid in full for those deliverables.

2.3 Confidentiality
The Consultant shall not disclose Company confidential information to
any third party during the engagement or for two years afterwards.

3.1 Term and Notice
This agreement starts on the signature date and either party may end it
by giving fourteen days written notice to the other party.

3.2 Substitution
The Consultant may provide a substitute consultant of equivalent skill
with the prior written consent of the Company.

3.3 Non Solicitation
The Consultant shall not solicit Company employees for twelve months
after the engagement ends, subject to clause 3.1.

4.1 Liability
The Consultant liability for negligence shall be capped at the fees paid
in the three months before the negligent act.

4.2 Governing Law
This agreement shall be governed by the laws of England and Wales and
the courts of London shall have exclusive jurisdiction.
"""

LEASE = """\
Office Lease between the Landlord and the Tenant.

1.1 Premises and Term
The Landlord shall let the office premises on the third floor to the
Tenant for a term of five years from the commencement date.

1.2 Rent and Payment
The Tenant shall pay rent monthly in advance on the first day of each
month by bank transfer to the Landlord nominated account.

1.3 Rent Review
The rent shall be reviewed upward only on each anniversary of the
commencement date in line with the consumer price index.

2.1 Repairs and Maintenance
The Tenant must keep the interior of the premises in good repair. The
Landlord shall maintain the roof, structure and exterior walls.

2.2 Insurance
The Landlord shall insure the building against fire and flood. The
Tenant must insure its own contents and equipment kept at the premises.

2.3 Alterations
The Tenant may not make structural alterations to the premises without
the prior written consent of the Landlord.

3.1 Break Clause
The Tenant may end this lease early at the end of year three by giving
six months written notice and paying rent up to the break date.

3.2 Assignment and Subletting
The Tenant shall not assign this lease or sublet the premises without
the written consent of the Landlord, which must not be unreasonably
withheld.

3.3 Deposit
The Tenant shall pay a security deposit equal to three months rent. The
Landlord must return the deposit within twenty one days after the lease
ends, less any sums properly due.

4.1 Service Charge
The Tenant shall pay a service charge covering cleaning of common areas,
lift maintenance and building security, reconciled annually.

4.2 Landlord Access
The Landlord may enter the premises on forty eight hours notice to
inspect the condition of the premises or carry out repairs.
"""

NDA = """\
Mutual Non Disclosure Agreement between the Disclosing Party and the
Receiving Party.

1.1 Definition of Confidential Information
Confidential information means non public business, technical and
financial information disclosed by the Disclosing Party to the Receiving
Party, whether marked confidential or not.

1.2 Duty of Confidence
The Receiving Party shall keep confidential information secret and shall
use it only to evaluate the proposed business relationship.

1.3 Permitted Disclosure
The Receiving Party may disclose confidential information to its
employees and advisers who need to know it, provided they are bound by
similar confidentiality duties.

2.1 Exclusions
Confidential information does not include information that is public,
already known to the Receiving Party, or independently developed without
using the disclosed information.

2.2 Compelled Disclosure
If the Receiving Party must disclose confidential information by law or
court order, the Receiving Party shall give prompt notice to the
Disclosing Party so it may seek a protective order.

2.3 Return of Materials
On request the Receiving Party must return or destroy all documents and
copies containing confidential information within ten business days.

3.1 Duration
The confidentiality duties in this agreement shall survive for three
years from the date of disclosure of the information.

3.2 No Licence
Nothing in this agreement grants the Receiving Party any licence or
intellectual property rights in the confidential information.

3.3 Remedies
The Disclosing Party may seek an injunction if the Receiving Party
breaches this agreement, because damages alone may be inadequate.

4.1 No Warranty
Confidential information is provided as is and the Disclosing Party
makes no warranty about its accuracy or completeness.

4.2 Entire Agreement
This agreement is the entire agreement about confidentiality between
the parties and replaces all earlier discussions on that subject.
"""

CONTRACTS: dict[str, str] = {
    "saas": SAAS, "consulting": CONSULTING, "lease": LEASE, "nda": NDA,
}


@dataclass(frozen=True)
class Question:
    text: str
    doc: str | None      # None = unanswerable
    clause: str | None
    kind: str = "direct"  # direct | paraphrase | crossref | unanswerable


def _q(text, doc, clause, kind="direct"):
    return Question(text, doc, clause, kind)


QUESTIONS: list[Question] = [
    _q("How far in advance must the Supplier issue each invoice before renewal?", "saas", "1.2"),
    _q("What interest rate applies to an overdue invoice paid late?", "saas", "1.3"),
    _q("What monthly platform availability percentage does the Supplier promise?", "saas", "2.1"),
    _q("How quickly must critical support tickets get a response?", "saas", "2.2"),
    _q("Within what time must a personal data breach be notified?", "saas", "2.3"),
    _q("How many days notice to terminate the subscription for convenience?", "saas", "3.1"),
    _q("When can a party terminate immediately for material breach?", "saas", "3.2"),
    _q("How long is Client data available for export after termination?", "saas", "3.3", "crossref"),
    _q("In which formats is exported Client data provided?", "saas", "3.4"),
    _q("What is the Supplier liability cap based on?", "saas", "4.1"),
    _q("Can the Client use the platform for another company operations?", "saas", "1.1"),
    _q("How do we get our records out when the software deal ends?", "saas", "3.4", "paraphrase"),
    _q("What deliverable must the Consultant produce at the end?", "consulting", "1.1"),
    _q("How soon must travel expenses be reimbursed after receipts?", "consulting", "1.2"),
    _q("When does the Consultant submit a monthly invoice listing days worked?", "consulting", "1.3"),
    _q("Is the Consultant an employee or independent contractor?", "consulting", "2.1"),
    _q("Who owns intellectual property in the deliverables after payment?", "consulting", "2.2"),
    _q("How long after the engagement must the Consultant keep information confidential?", "consulting", "2.3"),
    _q("How many days written notice to end the consulting agreement?", "consulting", "3.1"),
    _q("Can the Consultant send a substitute of equivalent skill?", "consulting", "3.2"),
    _q("For how long must the Consultant not solicit Company employees?", "consulting", "3.3", "crossref"),
    _q("What cap applies to Consultant liability for negligence?", "consulting", "4.1"),
    _q("Which courts have exclusive jurisdiction over the consulting agreement?", "consulting", "4.2"),
    _q("Who gets ownership of the work product once the bill is settled?", "consulting", "2.2", "paraphrase"),
    _q("How long is the office lease term and which floor?", "lease", "1.1"),
    _q("On which day of the month is rent payable in advance?", "lease", "1.2"),
    _q("How is rent reviewed on each anniversary?", "lease", "1.3"),
    _q("Who maintains the roof structure and exterior walls?", "lease", "2.1"),
    _q("Who insures the building against fire and flood?", "lease", "2.2"),
    _q("Can the Tenant make structural alterations without consent?", "lease", "2.3"),
    _q("When can the Tenant end the lease early under the break clause?", "lease", "3.1"),
    _q("Can the Tenant sublet the premises without Landlord consent?", "lease", "3.2"),
    _q("How large is the security deposit and when is it returned?", "lease", "3.3"),
    _q("What does the service charge cover for common areas?", "lease", "4.1"),
    _q("How much notice must the Landlord give to enter and inspect?", "lease", "4.2"),
    _q("When do we get the money back that we put down at the start?", "lease", "3.3", "paraphrase"),
    _q("Does confidential information need to be marked confidential?", "nda", "1.1"),
    _q("For what purpose may the Receiving Party use confidential information?", "nda", "1.2"),
    _q("To whom may the Receiving Party disclose information on a need to know basis?", "nda", "1.3"),
    _q("What information is excluded because it is public or independently developed?", "nda", "2.1"),
    _q("What must happen if disclosure is compelled by court order?", "nda", "2.2"),
    _q("Within how many business days must documents be returned or destroyed?", "nda", "2.3"),
    _q("How long do confidentiality duties survive after disclosure?", "nda", "3.1"),
    _q("Does the NDA grant any licence or intellectual property rights?", "nda", "3.2"),
    _q("Why may the Disclosing Party seek an injunction for breach?", "nda", "3.3"),
    _q("Is there a warranty about accuracy of confidential information?", "nda", "4.1"),
    _q("Does this agreement replace earlier discussions about confidentiality?", "nda", "4.2"),
    _q("How long must secrets stay secret after they are shared?", "nda", "3.1", "paraphrase"),
    _q("What is the Supplier share price and stock ticker?", None, None, "unanswerable"),
    _q("Which employee handbook governs holiday allowance for staff?", None, None, "unanswerable"),
    _q("What parking spaces are allocated to visitors at weekends?", None, None, "unanswerable"),
    _q("How are pension contributions calculated for retired directors?", None, None, "unanswerable"),
    _q("What colour must the office walls be painted each spring?", None, None, "unanswerable"),
    _q("Which airline tickets are booked for conference travel abroad?", None, None, "unanswerable"),
    _q("What bonus is payable if annual sales targets are exceeded?", None, None, "unanswerable"),
    _q("How often are fire drills rehearsed in the warehouse?", None, None, "unanswerable"),
]
