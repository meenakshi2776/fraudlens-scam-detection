"""Safety advice, chosen from the category and the indicators that fired."""

from app.services.results import Indicator
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM

CYBERCRIME_PORTAL = "https://cybercrime.gov.in/"
REPORT = (
    f"In India, report suspected cyber fraud at {CYBERCRIME_PORTAL} or call 1930. "
    "FraudLens does not file complaints for you."
)
BANK_CONTACT = (
    "If you already shared bank or card details or made a payment, call your bank now using the "
    "number on your card or its official website."
)

BY_INDICATOR = {
    "otp_request": "Do not share OTPs with anyone, including people who say they are from your bank.",
    "pin_request": "Do not share your PIN or CVV. You never need a UPI PIN to receive money.",
    "receive_by_paying": "Decline the UPI request. Entering your PIN sends money, it never receives it.",
    "password_request": "Do not send passwords. If you already did, change them from the official site.",
    "bank_details_request": "Do not send account, card, PAN or Aadhaar details in reply.",
    "kyc_update": "Check your KYC status in your bank's own app or at a branch, not through this message.",
    "threat": "Do not call numbers given in the message. Look up the organisation's number yourself.",
    "advance_fee": "Do not pay any fee to receive a job, parcel, loan or prize.",
    "payment_instruction": "Do not transfer money to an account you have not verified yourself.",
    "job_offer": "Confirm the job through contact details on the company's official careers page.",
    "investment_promise": "Check the adviser on the SEBI website before you invest anything.",
    "remote_access": "Do not install the app. If you already did, disconnect from the internet, "
    "uninstall it and contact your bank.",
    "instant_loan": "Do not pay a fee or install a loan app from this message. Check the lender on the RBI website.",
    "payroll_change": "Do not change payment details until you confirm it in person or on a known number.",
    "delivery_problem": "Check the parcel in the shop's or courier's official app.",
    "new_number": "Call the person on the number you already have before you reply.",
    "suspicious_link": "Do not open the link. Type the official address yourself or use the app.",
    "link_present": "Avoid the link. Open the official app or type the address yourself instead.",
}


def message_actions(category: str, indicators: list[Indicator]) -> list[str]:
    ids = {indicator.id for indicator in indicators}
    actions = [advice for key, advice in BY_INDICATOR.items() if key in ids]
    if category == LOW:
        actions.append(
            "No strong warning signs were found. If the message is unexpected, still confirm it "
            "through an official channel before acting."
        )
        return actions
    if category == MEDIUM:
        actions.append("Do not act on it until you confirm it with the sender another way.")
        return actions
    actions.append("Do not reply. Block the sender once you have saved a screenshot as evidence.")
    actions.append(BANK_CONTACT)
    actions.append(REPORT)
    return actions


def url_actions(category: str, brand_site: str | None) -> list[str]:
    if category == LOW:
        return [
            "No strong warning signs were found in the address itself. That does not prove the "
            "page is safe.",
            "Before you sign in or pay, check that the address is exactly the one you expect.",
        ]
    actions = []
    if brand_site:
        actions.append(f"To reach the real service, type {brand_site} yourself or use its app.")
    if category == MEDIUM:
        actions.append("Avoid signing in, paying or downloading anything from this address.")
        actions.append("If someone sent it to you, ask them another way whether it is genuine.")
        return actions
    actions.append("Do not open this address, and do not enter passwords, OTPs or card details.")
    actions.append("If you already entered a password there, change it from the official website.")
    actions.append(BANK_CONTACT)
    if category in (HIGH, CRITICAL):
        actions.append(REPORT)
    return actions
