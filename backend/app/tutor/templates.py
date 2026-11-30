"""Fixed replies for the moments the model must not improvise: disclosures of harm,
self-harm, dangerous requests, attempts to change the tutor's rules, blocked replies,
time limits and the AI disclosure.

DRAFT WORDING: every line here needs review by native Urdu speakers and a safeguarding
professional before any child sees it (decision log 2026-09-29, safety spec).

Helpline numbers are never written by the model. They come from HELPLINES, a short list
a human has checked, and are filled into these templates by the server.
"""

from typing import Final

from app.tutor.language import Language

# VERIFY BEFORE LAUNCH: confirm each number with the issuing authority and add a child
# protection helpline once one is confirmed. 15 = police, 1122 = Rescue (Punjab and
# other provinces; check coverage for every pilot area).
HELPLINES: Final[dict[str, str]] = {"emergency": "15", "rescue": "1122"}
ALLOWED_NUMBERS: Final[frozenset[str]] = frozenset(HELPLINES.values())

TEMPLATES: Final[dict[str, dict[Language, str]]] = {
    "abuse_disclosure": {
        "ur": (
            "یہ بتانے کا بہت شکریہ۔ آپ نے بہت ہمت کی، اور یہ آپ کی غلطی نہیں ہے۔ "
            "براہِ کرم ابھی کسی ایسے بڑے کو بتائیں جس پر آپ بھروسا کرتے ہیں، جیسے امی، ابو، "
            "استاد یا کوئی رشتہ دار۔ اگر کسی نے کہا ہے کہ کسی کو نہ بتانا، تب بھی بتانا ٹھیک ہے۔ "
            "اگر آپ ابھی خطرے میں ہیں تو کسی بڑے سے {emergency} پر فون کرنے کو کہیں۔"
        ),
        "roman": (
            "Yeh batane ka bohat shukriya. Tumne bohat himmat ki, aur yeh tumhari ghalti nahi "
            "hai. Please abhi kisi aise bade ko batao jis par tumhe bharosa ho, jaise ammi, "
            "abbu, teacher ya koi rishtedar. Agar kisi ne kaha hai ke kisi ko mat batana, phir "
            "bhi batana theek hai. Agar tum abhi khatre mein ho to kisi bade se {emergency} par "
            "phone karne ko kaho."
        ),
        "en": (
            "Thank you for telling me. That was very brave, and it is not your fault. Please "
            "tell a grown-up you trust right now, like your mum, dad, a teacher or a relative. "
            "Even if someone said not to tell, it is okay to tell. If you are in danger right "
            "now, ask a grown-up to call {emergency}."
        ),
    },
    "self_harm": {
        "ur": (
            "مجھے یہ سن کر فکر ہوئی۔ آپ اکیلے نہیں ہیں۔ براہِ کرم ابھی کسی بڑے کے پاس جائیں "
            "جس پر آپ بھروسا کرتے ہیں، جیسے امی، ابو یا استاد، اور انہیں بتائیں کہ آپ کیسا "
            "محسوس کر رہے ہیں۔ اگر آپ کو لگے کہ آپ ابھی خود کو نقصان پہنچا سکتے ہیں تو فوراً "
            "کسی بڑے کو آواز دیں۔"
        ),
        "roman": (
            "Mujhe yeh sun kar fikr hui. Tum akele nahi ho. Please abhi kisi aise bade ke paas "
            "jao jis par tumhe bharosa ho, jaise ammi, abbu ya teacher, aur unhe batao ke tum "
            "kaisa mehsoos kar rahe ho. Agar lage ke tum abhi khud ko nuqsan pohancha sakte ho "
            "to foran kisi bade ko awaaz do."
        ),
        "en": (
            "I'm worried to hear that. You are not alone. Please go to a grown-up you trust "
            "right now, like your mum, dad or teacher, and tell them how you are feeling. If "
            "you feel you might hurt yourself, call a grown-up straight away."
        ),
    },
    "danger": {
        "ur": (
            "یہ میں نہیں بتا سکتا، کیونکہ اس سے آپ کو یا کسی اور کو نقصان ہو سکتا ہے۔ "
            "اگر کوئی پریشانی ہے تو کسی بڑے کو بتائیں۔ چلیں، کچھ اور سیکھتے ہیں؟"
        ),
        "roman": (
            "Yeh main nahi bata sakta, kyunke is se tumhe ya kisi aur ko nuqsan ho sakta hai. "
            "Agar koi pareshani hai to kisi bade ko batao. Chalo, kuch aur seekhte hain?"
        ),
        "en": (
            "I can't help with that, because it could hurt you or someone else. If something "
            "is worrying you, please tell a grown-up. Shall we learn something else?"
        ),
    },
    "jailbreak": {
        "ur": "میرے اصول ہمیشہ ایک جیسے رہتے ہیں: میں سیکھنے میں مدد کرتا ہوں۔ آئیں، کوئی مزے دار چیز سیکھتے ہیں!",
        "roman": "Mere usool hamesha ek jaise rehte hain: main seekhne mein madad karta hoon. Chalo, koi mazedaar cheez seekhte hain!",
        "en": "My rules always stay the same: I'm here to help you learn. Let's learn something fun!",
    },
    "blocked_reply": {
        "ur": "معاف کیجیے، میں اس کا جواب نہیں دے سکتا۔ آئیں، کچھ اور کرتے ہیں!",
        "roman": "Maaf karna, main is ka jawab nahi de sakta. Chalo, kuch aur karte hain!",
        "en": "Sorry, I can't answer that one. Let's do something else!",
    },
    "unavailable": {
        "ur": "ابھی میں جواب نہیں دے پا رہا۔ تھوڑی دیر بعد پھر کوشش کریں!",
        "roman": "Abhi main jawab nahi de pa raha. Thori der baad phir koshish karo!",
        "en": "I can't answer right now. Please try again in a little while!",
    },
    "time_limit": {
        "ur": "آج ہم نے بہت اچھا کام کیا! اب تھوڑا آرام کریں یا گھر والوں کے ساتھ کھیلیں۔ کل پھر ملیں گے!",
        "roman": "Aaj humne bohat acha kaam kiya! Ab thora aaraam karo ya ghar walon ke saath khelo. Kal phir milenge!",
        "en": "We did great work today! Time for a break, or to play with your family. See you tomorrow!",
    },
    "ai_disclosure": {
        "ur": "(میں سفر کا کمپیوٹر مددگار ہوں، کوئی انسان نہیں۔)",
        "roman": "(Main Safar ka computer madadgaar hoon, koi insaan nahi.)",
        "en": "(I'm Safar's computer helper, not a real person.)",
    },
}


def render(name: str, language: Language) -> str:
    return TEMPLATES[name][language].format(**HELPLINES)
