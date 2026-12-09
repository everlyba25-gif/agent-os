import gettext
import os
from dotenv import load_dotenv

load_dotenv()

def get_translator():
    locale_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'locales')
    lang = os.getenv("LANGUAGE", "vi")
    
    try:
        translator = gettext.translation('base', localedir=locale_dir, languages=[lang])
    except FileNotFoundError:
        translator = gettext.NullTranslations()
        
    return translator.gettext

_ = get_translator()
