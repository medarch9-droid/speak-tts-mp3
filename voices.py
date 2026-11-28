"""قائمة الأصوات المتاحة (أصوات Microsoft Edge المجانية).

أسماء اللغات والدول تُترجم في الواجهة من ملفات static/i18n/*.json
لإضافة صوت: أضف سطرًا (المعرّف، الاسم بالعربية، m للذكر أو f للأنثى).
"""

_RAW = {
    "ar": [
        ("ar-SA-HamedNeural", "حامد", "m"), ("ar-SA-ZariyahNeural", "زارية", "f"),
        ("ar-EG-ShakirNeural", "شاكر", "m"), ("ar-EG-SalmaNeural", "سلمى", "f"),
        ("ar-AE-HamdanNeural", "حمدان", "m"), ("ar-AE-FatimaNeural", "فاطمة", "f"),
        ("ar-QA-MoazNeural", "معاذ", "m"), ("ar-QA-AmalNeural", "أمل", "f"),
        ("ar-KW-FahedNeural", "فهد", "m"), ("ar-KW-NouraNeural", "نورة", "f"),
        ("ar-BH-AliNeural", "علي", "m"), ("ar-BH-LailaNeural", "ليلى", "f"),
        ("ar-OM-AbdullahNeural", "عبدالله", "m"), ("ar-OM-AyshaNeural", "عائشة", "f"),
        ("ar-YE-SalehNeural", "صالح", "m"), ("ar-YE-MaryamNeural", "مريم", "f"),
        ("ar-IQ-BasselNeural", "باسل", "m"), ("ar-IQ-RanaNeural", "رنا", "f"),
        ("ar-JO-TaimNeural", "تيم", "m"), ("ar-JO-SanaNeural", "سناء", "f"),
        ("ar-SY-LaithNeural", "ليث", "m"), ("ar-SY-AmanyNeural", "أماني", "f"),
        ("ar-LB-RamiNeural", "رامي", "m"), ("ar-LB-LaylaNeural", "ليلى", "f"),
        ("ar-LY-OmarNeural", "عمر", "m"), ("ar-LY-ImanNeural", "إيمان", "f"),
        ("ar-TN-HediNeural", "الهادي", "m"), ("ar-TN-ReemNeural", "ريم", "f"),
        ("ar-DZ-IsmaelNeural", "إسماعيل", "m"), ("ar-DZ-AminaNeural", "أمينة", "f"),
        ("ar-MA-JamalNeural", "جمال", "m"), ("ar-MA-MounaNeural", "منى", "f"),
    ],
    "en": [
        ("en-US-AndrewNeural", "أندرو", "m"), ("en-US-GuyNeural", "غاي", "m"),
        ("en-US-JennyNeural", "جيني", "f"), ("en-US-AriaNeural", "آريا", "f"),
        ("en-GB-RyanNeural", "رايان", "m"), ("en-GB-SoniaNeural", "سونيا", "f"),
    ],
    "zh": [("zh-CN-YunxiNeural", "يونشي", "m"), ("zh-CN-XiaoxiaoNeural", "شياوشياو", "f")],
    "es": [("es-ES-AlvaroNeural", "ألفارو", "m"), ("es-ES-ElviraNeural", "إلفيرا", "f")],
    "hi": [("hi-IN-MadhurNeural", "مادهور", "m"), ("hi-IN-SwaraNeural", "سوارا", "f")],
    "pt": [("pt-BR-AntonioNeural", "أنطونيو", "m"), ("pt-BR-FranciscaNeural", "فرانشيسكا", "f")],
    "fr": [("fr-FR-HenriNeural", "هنري", "m"), ("fr-FR-DeniseNeural", "دينيس", "f")],
    "ru": [("ru-RU-DmitryNeural", "دميتري", "m"), ("ru-RU-SvetlanaNeural", "سفيتلانا", "f")],
    "tr": [("tr-TR-AhmetNeural", "أحمد", "m"), ("tr-TR-EmelNeural", "أمل", "f")],
    "ur": [("ur-PK-AsadNeural", "أسد", "m"), ("ur-PK-UzmaNeural", "عظمى", "f")],
    "de": [("de-DE-ConradNeural", "كونراد", "m"), ("de-DE-KatjaNeural", "كاتيا", "f")],
    "fa": [("fa-IR-FaridNeural", "فريد", "m"), ("fa-IR-DilaraNeural", "دلارا", "f")],
    "id": [("id-ID-ArdiNeural", "أردي", "m"), ("id-ID-GadisNeural", "غاديس", "f")],
    "it": [("it-IT-DiegoNeural", "دييغو", "m"), ("it-IT-ElsaNeural", "إلسا", "f")],
    "ja": [("ja-JP-KeitaNeural", "كيتا", "m"), ("ja-JP-NanamiNeural", "نانامي", "f")],
}

# الدولة تظهر بجانب اسم الصوت فقط في اللغات التي لها أكثر من لهجة
_SHOW_COUNTRY = {"ar", "en"}


def _voice(lang, id_, name_ar, gender):
    return {
        "id": id_,
        "name": id_.split("-")[2].removesuffix("Neural"),
        "name_ar": name_ar,
        "country": id_.split("-")[1] if lang in _SHOW_COUNTRY else None,
        "gender": gender,
    }


VOICES = [{"code": lang, "voices": [_voice(lang, *v) for v in items]}
          for lang, items in _RAW.items()]
