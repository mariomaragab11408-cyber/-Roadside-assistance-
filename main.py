import os
import time
import cv2
import pygame
import speech_recognition as sr
from gtts import gTTS
from geopy.distance import geodesic
from PIL import Image
from google import genai

# --- 1. الإعدادات والتهيئـة ---
pygame.mixer.init()

# تأكد من وضع مفتاح الـ API الخاص بـ Google هنا لتشغيل الكاميرا والذكاء الاصطناعي
# os.environ["GEMINI_API_KEY"] = "YOUR_API_KEY_HERE"

# قاعدة بيانات المحطات (كمثال: خط الطول ودائرة العرض لكل محطة)
STATIONS = [
    {"name": "محطة التحرير", "coords": (30.0444, 31.2357)},
    {"name": "محطة رمسيس", "coords": (30.0626, 31.2468)},
    {"name": "محطة الدقي", "coords": (30.0382, 31.2114)}
]

# --- 2. دالة النطق الصوتي (مخرجات الصوت) ---
def speak(text):
    print(f"[التطبيق صوّت]: {text}")
    try:
        tts = gTTS(text=text, lang='ar')
        tts.save("speech.mp3")
        pygame.mixer.music.load("speech.mp3")
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        pygame.mixer.music.unload()
        os.remove("speech.mp3")
    except Exception as e:
        print(f"خطأ في تشغيل الصوت: {e}")

# --- 3. دالة الاستماع لصوت المستخدم (المدخلات) ---
def listen():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("[الميكروفون يعمل]... تحدث الآن...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            text = recognizer.recognize_google(audio, lang='ar-EG')
            print(f"[المستخدم قال]: {text}")
            return text
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            speak("عذراً، هناك مشكلة في الاتصال بالإنترنت للتعرف على الصوت.")
            return ""
        except Exception:
            return ""

# --- 4. دالة الكاميرا ووصف المكان بالذكاء الاصطناعي ---
def capture_and_describe_environment():
    speak("جاري تشغيل الكاميرا والتقاط صورة للمكان المحيط بك، لحظة واحدة.")
    cap = cv2.VideoCapture(0) # يفتح الكاميرا الافتراضية للجهاز
    
    if not cap.isOpened():
        speak("عذراً، لم أتمكن من تشغيل الكاميرا.")
        return

    ret, frame = cap.read()
    cap.release()

    if ret:
        image_path = "environment_snap.jpg"
        cv2.imwrite(image_path, frame)
        speak("تم التقاط الصورة بنجاح. جاري تحليلها ووصفها لك.")
        
        try:
            # استخدام مكتبة Google GenAI الحديثة ونموذج gemini-1.5-flash السريع
            client = genai.Client()
            raw_image = Image.open(image_path)
            
            prompt = "أنت مساعد ذكي للكفيف. صف هذه الصورة بدقة شديدة وموجزة باللغة العربية، ركز على العوائق، الطرق، الأبواب، أو أي لافتات تساعده على معرفة أين هو."
            
            response = client.models.generate_content(
                model='gemini-1.5-flash',
                contents=[raw_image, prompt]
            )
            
            speak(response.text)
        except Exception as e:
            print(f"خطأ في الـ AI: {e}")
            speak("لم أتمكن من الاتصال بالذكاء الاصطناعي لوصف الصورة، تأكد من وضع مفتاح الـ API الخاص بك.")
        
        if os.path.exists(image_path):
            os.remove(image_path)
    else:
        speak("فشل التقاط الصورة من الكاميرا.")

# --- 5. نظام التتبع الصوتي والمحطات (الملاحة) ---
def run_navigation(target_station_name):
    speak(f"تم تفعيل الملاحة إلى {target_station_name}. سأقوم بتنبيهك عند الاقتراب من أي محطة.")
    
    # هنا نقوم بمحاكاة تحديث الموقع (GPS). 
    # في التطبيق الحقيقي على الهاتف، يتم استبدال هذه الإحداثيات بإحداثيات الـ GPS الحية للجهاز.
    simulated_user_route = [
        (30.0420, 31.2330), # نقطة البداية (قريب من التحرير)
        (30.0500, 31.2400), # في الطريق
        (30.0610, 31.2450)  # قريب من رمسيس
    ]
    
    for current_gps in simulated_user_route:
        # فحص المسافة بين المستخدم الحالي وكل المحطات المسجلة في النظام
        for station in STATIONS:
            distance = geodesic(current_gps, station["coords"]).meters
            
            # إذا كانت المسافة أقل من 400 متر، يتم تنبيه المستخدم صوّتياً
            if distance < 400:
                speak(f"انتبه، أنت الآن تقترب من {station['name']}.")
                time.sleep(1)
                
                if station["name"] == target_station_name:
                    speak(f"لقد وصلنا تماماً إلى وجهتك: {station['name']}. يمكنك النزول الآن بأمان.")
                    return
        
        time.sleep(3) # فحص الموقع كل 3 ثوانٍ أثناء التحرك

# --- 6. المحرك الرئيسي والمحادثة المستمرة ---
def main():
    speak("أهلاً بك في نظام المساعد الذكي للمكفوفين. أنا أستمع إليك الآن، أين وجهتك اليوم؟ أو قل (صوّر لي المكان) إذا كنت تائهاً.")
    
    while True:
        command = listen()
        
        if not command:
            continue
        
        # ميزة الكاميرا ووصف المكان
        if "فين" in command or "أين أنا" in command or "صور" in command or "كاميرا" in command or "مكان" in command:
            capture_and_describe_environment()
            speak("هل تريد الذهاب إلى محطة معينة الآن؟")
            
        # ميزة الملاحة والمحطات
        elif "التحرير" in command or "رمسيس" in command or "الدقي" in command:
            selected_destination = ""
            if "التحرير" in command: selected_destination = "محطة التحرير"
            elif "رمسيس" in command: selected_destination = "محطة رمسيس"
            elif "الدقي" in command: selected_destination = "محطة الدقي"
            
            run_navigation(selected_destination)
            speak("هل يمكنني مساعدتك في أي شيء آخر؟")
            
        # ميزة إغلاق البرنامج صوّتياً
        elif "إغلاق" in command or "خروج" in command or "سلام" in command or "شكرا" in command:
            speak("العفو، في أمان الله ورافقتك السلامة.")
            break
        else:
            speak("عذراً، لم أسمعك جيداً. هل تريد الذهاب إلى محطة (التحرير، رمسيس، الدقي) أم تريد تشغيل الكاميرا؟")

if __name__ == "__main__":
    main()
