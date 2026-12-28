"""Rule-based indicators for messages.

Rules look for things a message asks the reader to do or believe. They are kept
separate from the model so the interface can show which finding came from where.
"""

import re
from dataclasses import dataclass

from app.services.regional_rules import REGIONAL_PATTERNS
from app.services.results import Indicator

MAX_FRAGMENTS = 3
MAX_NOTICE_CHARS = 400
# "Never share your OTP" is advice, not a request.
NEGATION = re.compile(
    r"(?:\bnot\b|n['’]t\b|\b(?:dont|wont|cant|cannot)\b|\bnever\b|\bwithout\b|\bavoid\b|\bbeware\b|\bmat\b|\bnahi\b)[^.!?\n]{0,40}$",
    re.IGNORECASE,
)

SECRET_VERBS = (
    r"(?:share|send|tell|provide|forward|enter|reply\s+with|give|submit|confirm|disclose|type|text)"
)
CODE_WORDS = r"(?:otp|one[\s-]?time\s+(?:password|code|pin)|verification\s+code|security\s+code)"
PIN_WORDS = r"(?:(?:upi|atm|card|debit|m)[\s-]?pin|cvv)"
AMOUNT = r"(?:rs\.?|inr|₹|\$|£|€)\s?\d[\d,.]*"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    explanation: str
    weight: float
    pattern: re.Pattern
    respects_negation: bool = False


def _rule(id, title, explanation, weight, *patterns, respects_negation=False) -> Rule:
    patterns += REGIONAL_PATTERNS.get(id, ())
    pattern = re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)
    return Rule(id, title, explanation, weight, pattern, respects_negation)


RULES = [
    _rule(
        "otp_request",
        "Asks for a one-time code",
        "Banks, delivery companies and support teams do not ask you to pass on an OTP. "
        "Whoever has the code can approve a payment or take over the account.",
        0.7,
        rf"\b{SECRET_VERBS}\b[^.!?\n]{{0,40}}\b{CODE_WORDS}\b",
        respects_negation=True,
    ),
    _rule(
        "pin_request",
        "Asks for a UPI PIN, card PIN or CVV",
        "A UPI PIN is only used to send money. Nobody needs it, or your CVV, to pay you.",
        0.75,
        rf"\b{SECRET_VERBS}\b[^.!?\n]{{0,40}}\b{PIN_WORDS}\b",
        respects_negation=True,
    ),
    _rule(
        "password_request",
        "Asks for a password or login",
        "Genuine services do not ask for passwords by message.",
        0.55,
        rf"\b{SECRET_VERBS}\b[^.!?\n]{{0,40}}\b(?:password|passcode|login\s+details|user\s?id)\b",
        r"\b(?:confirm|verify)\s+your\s+(?:password|login|credentials)\b",
        respects_negation=True,
    ),
    _rule(
        "bank_details_request",
        "Asks for bank or identity details",
        "Account, card, PAN and Aadhaar details let a stranger attempt payments or loans "
        "in your name.",
        0.5,
        rf"\b{SECRET_VERBS}\b[^.!?\n]{{0,40}}\b(?:bank(?:ing)?\s+details|account\s+(?:number|details)|"
        r"a/c\s+(?:no|number|details)|card\s+(?:number|details)|aadhaa?r|pan\s?(?:card|number)|ifsc)\b",
        respects_negation=True,
    ),
    _rule(
        "kyc_update",
        "Pushes you to update KYC or verify an account",
        "Messages that demand a KYC, PAN or account update through a link or phone number are "
        "one of the most common bank impersonation scams in India.",
        0.4,
        r"\b(?:update|verify|complete|submit|renew|link)\b[^.!?\n]{0,30}"
        r"\b(?:e?-?kyc|pan\s?(?:card|number)?|aadhaa?r|(?:your|bank|billing|the)\s+(?:account|a/c|information|details))\b",
        r"\b(?:kyc|pan\s?card)\b[^.!?\n]{0,30}\b(?:expired?|pending|suspend(?:ed)?|incomplete|not\s+updated)\b",
        respects_negation=True,
    ),
    _rule(
        "threat",
        "Threatens a penalty or loss of service",
        "Fear of losing an account, a connection or your freedom is used to stop you "
        "checking the claim first.",
        0.35,
        r"\b(?:will|would|shall|has|have|is|been|being|get|be)\s?(?:be|been)?\s?(?:temporarily\s+|permanently\s+)?"
        r"(?:block(?:ed)?|suspend(?:ed)?|deactivated?|disconnect(?:ed)?|terminated|locked|closed|"
        r"restricted|disabled|cancell?ed|seized|frozen)\b",
        r"\b(?:legal\s+action|arrest(?:ed)?|warrant|police\s+case|court\s+case|digital\s+arrest|"
        r"\bfir\b|prosecut\w+|money\s+launder\w+)\b",
        r"\bband\s+ho\s+ja(?:y|e)\w*",
    ),
    _rule(
        "urgency",
        "Creates urgency",
        "Tight deadlines are meant to make you act before you think or ask someone.",
        0.2,
        r"\b(?:urgent(?:ly)?|immediate(?:ly)?|asap|act\s+(?:now|fast)|right\s+away|hurry|turant|"
        r"final\s+(?:notice|warning|reminder)|last\s+(?:chance|warning)|expires?\s+(?:today|tonight|soon))\b",
        r"\bwithin\s+(?:the\s+next\s+)?\d+\s*(?:hours?|hrs?|minutes?|mins?)\b",
        r"\b(?:today|tonight)\s+(?:itself|only|at\s+\d[\d.:]*(?:\s?[ap]m)?)",
    ),
    _rule(
        "prize",
        "Claims you won a prize or lottery",
        "You cannot win a draw you never entered. The next step is usually a fee or a request "
        "for bank details.",
        0.5,
        r"\b(?:you(?:'ve|\s+have)?|your\s+\w+(?:\s+\w+)?\s+has)\s+(?:been\s+)?(?:won|win)\b",
        r"\b(?:lottery|lucky\s+(?:draw|winner|customer)|jackpot|sweepstakes?|prize\s+money|cash\s+prize|kbc)\b",
        r"\b(?:claim|collect|redeem)\s+(?:your\s+|the\s+)?(?:\w+\s+){0,2}(?:prize|reward|winnings?|gift|cash|voucher)\b",
        r"\b(?:rewards?|gifts?|bonus)\s*(?:awaits?|(?:is|are)\s+waiting|(?:to|for)\s+our\s+(?:subscriber|customer|user)s?)",
        r"\bselected\s+(?:as\s+(?:a|the)\s+winner|to\s+receive|for\s+a\s+(?:free|cash))\b",
    ),
    _rule(
        "advance_fee",
        "Asks for a fee before you get something",
        "Real employers, courts, couriers and lotteries do not release a job, parcel or prize "
        "in exchange for a small upfront payment.",
        0.55,
        r"\b(?:registration|processing|security|training|joining|refundable|customs?|clearance|release|"
        r"re-?delivery|handling|activation|verification|application|token|shipping|admin(?:istration)?)\s+"
        r"(?:fees?|deposit|charges?|amount|duty)\b",
        r"\bsecurity\s+money\b",
    ),
    _rule(
        "payment_instruction",
        "Tells you to send money",
        "Treat any unexpected instruction to pay as unverified until you confirm it with the "
        "person or company another way.",
        0.3,
        rf"\b(?:pay|transfer|deposit|send|remit)\b[^.!?\n]{{0,25}}(?:{AMOUNT}|\b(?:money|payment|funds|amount)\b)",
        r"\b(?:scan\s+(?:this|the)\s+qr|approve\s+(?:the|this)\s+(?:collect|payment|upi)\s+request)\b",
        r"\b(?:gift\s?cards?|google\s+play\s+(?:card|code)s?|itunes\s+cards?|bitcoin|usdt)\b",
        respects_negation=True,
    ),
    _rule(
        "receive_by_paying",
        "Says you must approve or enter a PIN to receive money",
        "Receiving money by UPI never needs a PIN, a QR scan or an approval. Doing so sends "
        "your money out.",
        0.8,
        r"\b(?:enter|use|type|scan|approve|accept)\b[^.!?\n]{0,60}\bto\s+(?:receive|get|claim|collect|credit)\b"
        r"[^.!?\n]{0,30}\b(?:money|amount|cashback|refund|payment|rs|funds)\b",
        r"\b(?:upi|collect)\b[^.!?\n]{0,40}\b(?:to\s+receive|for\s+receiving)\b",
        r"\b(?:enter|use|type)\b[^.!?\n]{0,20}\bupi\s?pin\b[^.!?\n]{0,20}\bto\s+(?:receive|get|claim|collect)\b",
        respects_negation=True,
    ),
    _rule(
        "investment_promise",
        "Promises unrealistic returns",
        "No genuine investment guarantees profit. Registered advisers in India are listed by SEBI.",
        0.5,
        r"\b(?:guaranteed|assured|risk[\s-]?free|fixed\s+daily)\s+(?:\w+\s+)?(?:returns?|profits?|income|earnings?)\b",
        r"\bdouble\s+your\s+(?:money|investment|income)\b",
        r"\b\d{2,}\s?%\s+(?:\w+\s+)?(?:daily|weekly|monthly|returns?|profits?)\b",
        r"\b(?:crypto|forex|stock)\s+(?:trading\s+)?(?:tips?|signals?|group|investment\s+plan)\b",
    ),
    _rule(
        "job_offer",
        "Unsolicited or too-easy job offer",
        "Easy pay for simple tasks, with no interview, is typical of task and job scams.",
        0.35,
        r"\b(?:work\s+(?:from\s+home|online)|part[\s-]?time\s+(?:job|work)|online\s+job|data\s+entry\s+job|"
        r"no\s+(?:experience|interview|qualification)\s+(?:needed|required|necessary)|simple\s+tasks?)\b",
        rf"\bearn\b[^.!?\n]{{0,25}}(?:{AMOUNT}|\d[\d,-]+\s*(?:rs|rupees|/-|per|a\s+day|daily))",
        r"\b(?:like|review|rate)\s+(?:youtube|videos?|hotels?|products?)\b[^.!?\n]{0,30}\bearn\b",
    ),
    _rule(
        "remote_access",
        "Asks you to install an app or allow remote access",
        "Screen-sharing apps and APK files sent by message let the sender see your OTPs and "
        "control your phone.",
        0.65,
        r"\b(?:any\s?desk|team\s?viewer|quick\s?support|rust\s?desk|screen\s?shar(?:e|ing))\b",
        r"(?:\.apk\b|\bapk\s+(?:file|app)|\b(?:download|install)\b[^.!?\n]{0,20}\bapk\b)",
        respects_negation=True,
    ),
    _rule(
        "move_to_chat",
        "Moves the conversation to a private chat",
        "Scammers shift to WhatsApp or Telegram because it is harder to trace and moderate.",
        0.25,
        r"\b(?:contact|message|text|call|reach|join|add|chat|ping|dm)\b[^.!?\n]{0,40}\b(?:whats\s?app|telegram)\b",
        r"\b(?:wa\.me|t\.me|chat\.whatsapp\.com)/\S+",
    ),
    _rule(
        "new_number",
        "Claims to be someone you know on a new number",
        "Call the person on the number you already have before replying or sending money.",
        0.45,
        r"\b(?:mum|mom|dad|papa|mummy)\b[^\n]{0,80}\b(?:new\s+(?:number|phone)|phone\s+(?:is\s+)?(?:broke|broken|lost|smashed)|"
        r"(?:lost|broke|dropped)\s+my\s+phone)\b",
        r"\b(?:this\s+is\s+my|save\s+(?:this|my))\s+new\s+number\b",
        r"\b(?:mum|mom|dad|papa|mummy)\b[^\n]{0,100}\b(?:using\s+an?\s+(?:old|new|temporary|friend'?s)\s+(?:one|phone|number)|"
        r"dropped\s+my\s+(?:\w+[\s-])?phone|(?:save|text|message)\s+(?:me\s+on\s+)?this\s+(?:number|#))",
    ),
    _rule(
        "delivery_problem",
        "Reports a problem with a delivery",
        "Fake courier messages invent a failed delivery so that you follow a link or pay a fee. "
        "Check the order in the shop's or courier's own app.",
        0.25,
        r"\b(?:parcel|package|deliver(?:y|ies)|shipment|courier)\b[^\n]{0,80}\b(?:on\s+hold|held|could\s+not\s+be|"
        r"undeliver\w+|failed|missing|stopped|incomplete|incorrect|unable\s+to|cannot\s+(?:find|be)|returned)\b",
        r"\bschedule\s+a?\s*re-?delivery\b",
    ),
    _rule(
        "payroll_change",
        "Asks to change where salary or payments go",
        "Fraudsters pose as staff or suppliers to redirect payments. Confirm in person or on a "
        "known number.",
        0.45,
        r"\b(?:change|update|switch)\b[^.!?\n]{0,20}\bmy\s+(?:direct\s+deposit|dd|payroll|bank(?:ing)?)\b",
        r"\bchanged\s+my\s+bank\b",
    ),
    _rule(
        "money_bait",
        "Dangles money behind a button or link",
        "A surprise refund or credit with a prompt to tap or check is a common way to lead people "
        "to a fake page.",
        0.35,
        r"\b(?:credited|refund|cashback|compensation|grant|eligible)\b[^\n]{0,100}\b(?:(?:check|claim|apply)\s+now|"
        r"(?:tap|click)\s+(?:here|below|the\s+link|on))\b",
    ),
    _rule(
        "instant_loan",
        "Offers a loan with no checks",
        "Real lenders check your documents and credit history. Fake loan apps skip this to "
        "collect fees or personal data.",
        0.45,
        r"\bloan\b[^.!?\n]{0,40}\b(?:without|no)\s+(?:documents?|cibil|credit\s+check)\b",
    ),
    _rule(
        "inheritance",
        "Offers a share of a large fund or inheritance",
        "A stranger offering a share of a fortune is the classic advance-fee fraud.",
        0.6,
        r"\b(?:next\s+of\s+kin|inheritance|beneficiary\s+of|unclaimed\s+(?:funds?|money|deposit)|dormant\s+account|"
        r"late\s+(?:husband|father|client)|foreign\s+partner|abandoned\s+(?:funds?|sum))\b",
        r"\b(?:million|billion)\s+(?:us\s+|united\s+states\s+)?dollars\b",
    ),
    _rule(
        "disguised_text",
        "Uses disguised spelling",
        "Letters split by dots or swapped for look-alike characters are used to get past "
        "spam filters.",
        0.3,
        r"\b(?:[a-z][.*]){3,}[a-z]?\b",
        # Joiners are normal in Indian scripts and emoji, so they only count between Latin letters.
        r"[\u200b\u2060\ufeff]|(?<=[a-z])[\u200c\u200d](?=[a-z])",
        r"\b[a-z]*[\u0400-\u04ff]+[a-z]+\b",
        r"\b\d{1,3},[\dO]*O[\dO]*\b",
    ),
]  # fmt: skip

ORGANISATIONS = re.compile(
    r"\b(?:sbi|state\s+bank|hdfc|icici|axis\s+bank|kotak|pnb|canara\s+bank|bank\s+of\s+\w+|rbi|reserve\s+bank|"
    r"paytm|phonepe|google\s?pay|gpay|npci|income\s?tax|uidai|epfo|customs|cyber\s+(?:cell|crime)|police|cbi|trai|"
    r"narcotics|electricity\s+(?:board|office|department)|india\s?post|fedex|dhl|bluedart|usps|royal\s+mail|irctc|"
    r"amazon|flipkart|netflix|paypal|apple|microsoft|whatsapp|facebook|instagram|jio|airtel|kbc|irs|hmrc)\b",
    re.IGNORECASE,
)
PRESSURE_RULES = {
    "otp_request", "pin_request", "password_request", "bank_details_request", "kyc_update",
    "threat", "prize", "advance_fee", "payment_instruction", "receive_by_paying", "remote_access",
}  # fmt: skip
IMPERSONATION = (
    "impersonation",
    "May be impersonating a known organisation",
    "It names a well-known organisation while making a demand. Names in a message prove nothing. "
    "Contact the organisation using details from its official website or app.",
    0.2,
)
NEGATED_INSIDE = re.compile(r"\b(?:never|not|don'?t|mat|nahi)\b|\s(?:न|ना|मत|नहीं)\s", re.IGNORECASE)
ROUTINE_NOTICE = re.compile(
    rf"{AMOUNT}[^\n]{{0,60}}\b(?:debited|credited|withdrawn|spent|paid|received|sent|transferred)\b"
    rf"|\b(?:debited|credited|withdrawn|spent|paid|received|sent|txn|transaction)\b[^\n]{{0,60}}{AMOUNT}"
    r"|\b(?:shipped|dispatched|out\s+for\s+delivery|(?:was|been|is)\s+delivered|will\s+be\s+delivered)\b"
    r"|\b(?:recharge|payment)\b[^.\n]{0,60}\b(?:successful(?:ly)?|completed)\b"
    rf"|\b\d{{4,8}}\s+is\s+(?:your|the)\b[^.\n]{{0,40}}\b{CODE_WORDS}\b"
    rf"|\b{CODE_WORDS}\b[^.\n]{{0,60}}\bis\s+\d{{4,8}}\b",
    re.IGNORECASE,
)
# Any of these turns a notice into a prompt to act.
CALL_TO_ACTION = re.compile(
    r"\b(?:click|tap|check\s+now|claim|verify|call|contact|whats\s?app)\b[^\n]{0,40}(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}\s?\d{5}\b"
    r"|\b(?:click|tap|check\s+now|claim|reply)\b|<(?:URL|PHONE_NUMBER)>",
    re.IGNORECASE,
)
ONE_TIME_CODE = re.compile(
    rf"\b\d{{4,8}}\b[^.!?\n]{{0,40}}\b{CODE_WORDS}\b|\b{CODE_WORDS}\b[^.!?\n]{{0,60}}\b\d{{4,8}}\b",
    re.IGNORECASE,
)


def _find(rule: Rule, text: str) -> tuple[str, ...]:
    fragments: list[str] = []
    for match in rule.pattern.finditer(text):
        # The prefix is included because the negation may sit inside the match itself.
        before = text[max(0, match.start() - 60) : match.start()]
        if rule.respects_negation and (NEGATION.search(before) or NEGATED_INSIDE.search(match[0])):
            continue
        fragment = match[0].strip()
        if fragment and fragment.lower() not in (f.lower() for f in fragments):
            fragments.append(fragment)
    return tuple(fragments[:MAX_FRAGMENTS])


def find_indicators(text: str) -> list[Indicator]:
    found = []
    for rule in RULES:
        fragments = _find(rule, text)
        if fragments:
            found.append(Indicator(rule.id, rule.title, rule.explanation, rule.weight, fragments))
    organisation = ORGANISATIONS.search(text)
    if organisation and any(i.id in PRESSURE_RULES for i in found):
        found.append(Indicator(*IMPERSONATION, (organisation[0],)))
    return found


def is_routine_notice(text: str) -> bool:
    """A bank, delivery, recharge or OTP notice that asks for nothing."""
    return (
        len(text) <= MAX_NOTICE_CHARS
        and bool(ROUTINE_NOTICE.search(text))
        and not CALL_TO_ACTION.search(text)
    )


def contains_one_time_code(text: str) -> bool:
    return bool(ONE_TIME_CODE.search(text))
