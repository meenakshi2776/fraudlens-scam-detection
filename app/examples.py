"""Demonstration messages. All of them were written for this app; none is a real report.

Names, companies and links are invented. Links use the reserved .example ending
wherever the ending itself is not part of the demonstration.
"""

EXAMPLES = [
    {
        "id": "job-offer",
        "title": "Fake job offer",
        "kind": "message",
        "expected": "suspicious",
        "text": "Congratulations! You are selected for a work from home data entry job. Salary "
        "Rs 45,000 per month, no interview required. Pay Rs 1,499 registration fee today to "
        "confirm your seat. Contact HR on WhatsApp 90000 00000.",
    },
    {
        "id": "bank-notice",
        "title": "Fake bank notification",
        "kind": "message",
        "expected": "suspicious",
        "text": "Dear SBI customer, your account will be blocked today because your KYC is not "
        "updated. Update your PAN card immediately at http://sbi-kyc-verify.example.xyz/login "
        "to avoid suspension.",
    },
    {
        "id": "upi-request",
        "title": "Suspicious UPI request",
        "kind": "message",
        "expected": "suspicious",
        "text": "Hi, I am buying your sofa from the listing. I have sent a request for Rs 8,000. "
        "Please approve the request and enter your UPI PIN to receive the payment.",
    },
    {
        "id": "lottery",
        "title": "Lottery scam",
        "kind": "message",
        "expected": "suspicious",
        "text": "Your mobile number has won Rs 25,00,000 in the All India Lucky Draw. To claim your "
        "prize, send your bank account number and Rs 5,500 processing fee to the lottery manager.",
    },
    {
        "id": "phishing-link",
        "title": "Phishing link",
        "kind": "url",
        "expected": "suspicious",
        "text": "http://paypa1-account-verify.example.top/signin/confirm.php",
    },
    {
        "id": "delivery-scam",
        "title": "Fake delivery notification",
        "kind": "message",
        "expected": "suspicious",
        "text": "India Post: your parcel is on hold due to an incomplete address. Pay a Rs 25 "
        "re-delivery fee within 12 hours at http://indiapost-redelivery.example.top or it will "
        "be returned.",
    },
    {
        "id": "job-update",
        "title": "Genuine job application update",
        "kind": "message",
        "expected": "legitimate",
        "text": "Hi Priya, thank you for applying for the Data Analyst role in our Pune office. We "
        "have received your application and will let you know about the next steps in about two "
        "weeks. There is no fee at any stage of our hiring process. Regards, Talent Team",
    },
    {
        "id": "delivery-update",
        "title": "Genuine delivery notification",
        "kind": "message",
        "expected": "legitimate",
        "text": "Your order 40211 has been shipped and is out for delivery today between 2 PM and "
        "5 PM. You can track it in the app.",
    },
]
