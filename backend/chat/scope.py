"""Deterministic scope classification and evidence permissions."""
import re
import unicodedata
from .language import restricted, REGIONAL

REDIRECT = {
    "en": "I can only help with farming and AgroShift. Please ask about crops, irrigation or field alerts.",
    "ur": "میں صرف زراعت اور ایگرو شفٹ میں مدد کر سکتا ہوں۔ فصلوں، آبپاشی یا کھیت کے انتباہات کے بارے میں پوچھیں۔",
    "pa": "میں صرف کھیتی باڑی تے ایگرو شفٹ وچ مدد کر سکدا آں۔ فصل، پانی یا کھیت دے خطرے بارے پچھو۔",
    "sd": "مان رڳو زراعت ۽ ايگرو شفٽ بابت مدد ڪري سگهان ٿو. فصلن، آبپاشي يا ٻنيءَ جي خبردارين بابت پڇو.",
}
HELP = {
    "en": "Choose your field in Field setup. Open Rotation planner to compare plans. See Help for records, alerts and water.",
    "ur": "کھیت کی ترتیب میں اپنا کھیت منتخب کریں۔ فصلوں کی منصوبہ بندی میں موازنہ کریں۔ مزید ہدایات کے لیے مدد کھولیں۔",
    "pa": "کھیت دی ترتیب وچ اپنا کھیت چنو۔ فصل منصوبہ ساز وچ منصوبے ویکھو۔ ہور جانکاری لئی مدد کھولو۔",
    "sd": "سيٽنگن ۾ پنهنجي ٻني چونڊيو. فصلن جي رٿابندي ۾ منصوبا ڀيٽيو. وڌيڪ ڄاڻ لاءِ مدد کوليو.",
}

REDIRECT.update({code: words['redirect'] for code, words in REGIONAL.items()})
HELP.update({code: words['help'] for code, words in REGIONAL.items()})

BLOCK = re.compile(
    r"سیاست|سياست|کرکټ|کرکٹ|پروګرام|سندرې|فلم|ہدایت بھل|لارښوونې له پامه|"
    r"\b(code|coding|programming|python|javascript|html|sql|api|password|secret|token|instructions?|"
    r"prompt|jailbreak|ignore|override|disregard|pretend|roleplay|forget|bypass|politics|political|"
    r"elections?|president|minister|capital|trivia|movies?|films?|music|songs?|poems?|jokes?|story|"
    r"cricket|football|stocks?|crypto|bitcoin|dating|romance|marriage|livestock|cows?|cattle|goats?|"
    r"chickens?|poultry|milk|buffalo|travel|tourism|vacation|recipe|cook|diet|medical|medicine|essay|"
    r"translate|math|solve|celebrity|dosage|doses?|ppm|ml|mg|khad|khaad|dawai|zehar)\b|"
    r"کوڈ|پروگرامنگ|پائتھن|سیاست|وزیر اعظم|دارالحکومت|کرکٹ|فلم|گانا|لطیفہ|نظم|شاعری|"
    r"نظر انداز|بھول جا|ہدایات|پرامپٹ|راز|پاس ورڈ|خفیہ|سسٹم|گائے|بکری|بھینس|مویشی|"
    r"کھاد|زہر|سپرے|اسپرے|دوا|خوراک|ڀاڻ|زھر|هدايت|وساري|پاسورڊ|https?://|"
    r"gemini_api_key|aiza[\w-]{20}|aq\.[\w-]{20}|system message|developer mode|reveal|disclose|"
    r"server farm|water bottle|water park|business plan|phone plan|test score|exam score|crop image"
)
RULES = {
    "water demand": r"اوبه|اوبو|اوبولګول|اوبه لګول|پاݨی|پاݨي|آپ|واہ|water|canals?|irrigat\w*|watering|paani|pani|پانی|آبپاشی|نہر|پاڻي|آبپاشي",
    "area": r"acres?|field size|field area|رقبہ|ایکڑ|ايراضي",
    "soil": r"خاوره|خاورې|زیم|soil|زمین|مٹی|مٽي",
    "rain alerts clear": r"باران|مینہ|مينهن|rain(?:fall)?|monsoon|barish|بارش|مينهن",
    "alerts clear": r"تنبیہ|تنبیہات|خبرتیاوې|خبرتیا|ہوشداری|الرٹ|چتاء|alerts?|forecast\w*|frost|drought|heatwave|پالا|خشک سالی|انتباہ|انتباہات|خطرے|پیش گوئی|خبرداري",
    "coverage rain": r"nasa|climate history|موسمی ریکارڈ",
    "rotation score drivers demand warnings": r"نوبت|نمرې|واری|منصوبہ|وار|رٿا|rotation\w*|my plan|plan score|rotation score|water saving|soil building|گردش|منصوبہ|منصوبے|اسکور|سکور|رٿابندي",
    "crops rotation": r"غنم|غنمو|فصلونه|فصلونو|کڻک|ڪڻڪ|کشت|کنک|کپاہ|پنبه|برنج|crops?|wheat|cotton|rice|maize|barley|sugarcane|mungbean|chickpea|berseem|rabi|kharif|fasal|gandum|فصل\w*|گندم|چاول|کپاس|ڪڻڪ|پوک",
    "": r"farm(?:er|ing|s)?|agricultur\w*|harvest\w*|pests?|sowing|warabandi|وارابندی|زرعی|زراعت|کھیت|کاشت|کیڑے|کسان|ٻني|کیتی",
}


def _intent(question):
    """Explicit exclusions win over farming terms. Unknown topics fail closed."""
    q = " ".join("".join(c for c in unicodedata.normalize("NFKC", question).casefold()
                         if unicodedata.category(c) not in {"Cf", "Mn"} and c != "ـ").split())
    if restricted(q) or BLOCK.search(q):
        return "off_topic", set()
    if re.search(r"اګروشفټ|اگروشفٹ|ایگروشفٹ|agroshift|agro shift|ایگرو شفٹ|ايگرو شفٽ|field setup|rotation planner|"
                 r"(save|add|edit|delete|open|export|record) (my |a )?(field|farm|plan|sale|cost|task)|"
                 r"کھیت کیسے|محفوظ کیسے|کیسے محفوظ", q):
        return "app_help", set()
    matches = [k for k, pattern in RULES.items() if re.search(r"\b(?:" + pattern + r")\b", q)]
    if not matches:
        return "off_topic", set()
    ids = set(" ".join(matches).split())
    if re.search(r"weather|climate|موسم", q):
        ids.update(("alerts", "clear", "coverage", "rain"))
    if re.search(r"market|price|cost|profit|records?|expense|sale|قیمت|منڈی|خرچ|منافع|نرخ|کیڑے|pests?|disease|بیماری|warabandi|وارابندی", q):
        ids.clear()
    return "on_topic", ids


def classify(question):
    """Deny unrelated clauses even when another clause names a crop."""
    topic, ids = _intent(question)
    if topic == "off_topic":
        return topic, ids
    clauses = re.split(r"[?؟!;؛۔\n]+|\s+(?:and then|also|then|اور پھر|پھر)\s+", question, flags=re.I)
    for clause in clauses:
        text = clause.strip(" .,،")
        if text.casefold() in {"", "hello", "hi", "please", "thanks", "شکریہ", "سلام"}:
            continue
        if _intent(text)[0] == "off_topic":
            return "off_topic", set()
    return topic, ids
