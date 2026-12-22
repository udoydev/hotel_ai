# Viva notes (English + Bangla)

**Q: Is this just a CRUD app?**
A: No. The core rule is overlap-safe booking inside a database transaction with a row lock; four AI modules; two models are trained and evaluated against a baseline with a time-ordered split.
বাংলা: এটি শুধু CRUD নয়। বুকিং ওভারল্যাপ ট্রানজেকশন ও রো-লক দিয়ে আটকানো হয়; দুটি ML মডেল নিজে ট্রেন করে বেসলাইনের সাথে তুলনা করা হয়েছে।

**Q: Why not let the chatbot book rooms?**
A: LLMs can be wrong. The chatbot only calls allow-listed tools; booking needs the customer's Confirm click and the same server validation as normal booking.
বাংলা: LLM ভুল করতে পারে, তাই চ্যাটবট শুধু অনুমোদিত টুল ব্যবহার করে। বুকিং হয় কাস্টমারের Confirm ও সার্ভার ভ্যালিডেশনের পর।

**Q: Why a chronological split for forecasting?**
A: A random split would let the model see the future (data leakage) and give falsely good scores.
বাংলা: র‍্যান্ডম স্প্লিটে মডেল ভবিষ্যতের তথ্য দেখে ফেলে, তাই স্কোর মিথ্যা ভালো দেখায়। সময়ের ক্রম মেনে ভাগ করতে হয়।

**Q: Your sentiment accuracy is very high. Why?**
A: Only if trained on synthetic templated text (it is flagged as such). Real-review results are reported separately and will be lower.
বাংলা: সিন্থেটিক টেমপ্লেট টেক্সটে স্কোর বেশি আসে। বাস্তব রিভিউয়ের ফল আলাদা ও কম হবে।

**Q: Is the recommender AI?**
A: It is a transparent knowledge-based scorer (weights are assumptions, not learned). I do not claim it is machine learning.
বাংলা: এটি নিয়মভিত্তিক স্কোরিং; মেশিন লার্নিং দাবি করা হয়নি।

**Q: What are the limitations?**
A: Single hotel; payments are manually recorded (no gateway); the LLM path was tested only with a fake client; the revenue model, trained on the real Hotel Booking Demand data, beats a naive baseline but explains little variance (R² ≈ 0.03), and recursive multi-day forecasts degrade; the sentiment model is still trained on synthetic text; no usability study with real users yet. Double booking under concurrent requests IS tested on MySQL (10 threads; the test fails if the row lock is removed).
