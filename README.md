# ছবি থেকে 3D: চালু করার নিয়ম (সব ফ্রি প্ল্যানে)

ফাইল: main.py (সার্ভার), index.html ও app.js (পেজ), requirements.txt

## ১. Hugging Face টোকেন
1. huggingface.co-তে অ্যাকাউন্ট খুলে ইমেইল ভেরিফাই করুন।
2. Settings > Access Tokens > New token > ধরন "Read"। টোকেন কপি করুন।
টোকেন কাউকে দেবেন না, GitHub-এর ফাইলেও লিখবেন না।

## ২. GitHub
1. github.com-এ নতুন repository খুলুন।
2. "Add file > Upload files" দিয়ে এই ফোল্ডারের সব ফাইল আপলোড করুন (zip না, আনজিপ করা ফাইল)।

## ৩. Render
1. render.com > New > Web Service > আপনার repository বাছুন।
2. Language: Python 3
3. Build Command:  pip install -r requirements.txt
4. Start Command:  uvicorn main:app --host 0.0.0.0 --port $PORT
5. Instance Type: Free
6. Environment Variables:
   - HF_TOKEN = আপনার টোকেন
   - ACCESS_CODE = নিজের বানানো গোপন কোড (অন্যরা যেন আপনার GPU সময় শেষ না করে)
7. Deploy চাপুন। শেষে https://আপনার-নাম.onrender.com ঠিকানা পাবেন।

## ৪. UptimeRobot
1. uptimerobot.com > New monitor > HTTP(s)
2. URL: https://আপনার-নাম.onrender.com/ping
3. Interval: 5 minutes

## জেনে রাখুন
- UptimeRobot শুধু Render-এর সার্ভারকে ঘুমাতে দেয় না। AI-এর GPU সময় এতে বাড়ে না।
- ফ্রি Hugging Face অ্যাকাউন্টে দিনে মাত্র ৫ মিনিট GPU সময়।
- Render ফ্রি প্ল্যানে মাসে ৭৫০ ঘণ্টা: একটা সার্ভিস সারাক্ষণ চালানোর মতো, দুটোর মতো নয়।
- সার্ভার আবার চালু হলে তৈরি মডেল মুছে যায়, তাই সঙ্গে সঙ্গে ডাউনলোড করুন।
- AI চলে trellis-community/TRELLIS Space-এ (প্রতি মডেলে ১২০ সেকেন্ড GPU চায়)। এটা অন্যের চালানো ফ্রি ডেমো, বদলে গেলে বা বন্ধ হলে কাজ থেমে যাবে।
  অন্য কপি ব্যবহার করতে SPACE_ID ভেরিয়েবল দিন।
- সমস্যা হলে Render-এর "Logs" পেজের লাল লেখাটা কপি করে পাঠান।
