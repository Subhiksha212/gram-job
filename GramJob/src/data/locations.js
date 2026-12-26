// List of all 28 Indian States and 8 Union Territories with their main districts.
// Every district includes latitude (lat), longitude (lng), and localized names
// in all supported languages so dropdowns and nearest-district labels translate cleanly.

const L = (en, ta, hi, te, kn, ml, mr, bn, gu, pa) => ({
  en,
  ta,
  hi,
  te,
  kn,
  ml,
  mr,
  bn,
  gu,
  pa,
});

const locations = [
  {
    id: 'AP',
    type: 'state',
    name: L('Andhra Pradesh', 'ஆந்திரப் பிரதேசம்', 'आंध्र प्रदेश', 'ఆంధ్ర ప్రదేశ్', 'ಆಂಧ್ರ ಪ್ರದೇಶ', 'ആന്ധ്രാപ്രദേശ്', 'आंध्र प्रदेश', 'অন্ধ্রপ্রদেশ', 'આંધ્ર પ્રદેશ', 'ਆਂਧਰਾ ਪ੍ਰਦੇਸ਼'),
    districts: [
      { id: 'ap-vsp', lat: 17.6868, lng: 83.2185, name: L('Visakhapatnam', 'விசாகப்பட்டினம்', 'विशाखापत्तनम', 'విశాఖపట్నం', 'ವಿಶಾಖಪಟ್ಟಣಂ', 'വിശാഖപട്ടണം', 'विशाखापट्टणम', 'বিশাখাপত্তনম', 'વિશાખાપટ્ટનમ', 'ਵਿਸ਼ਾਖਾਪਟਨਮ') },
      { id: 'ap-vjw', lat: 16.5062, lng: 80.648, name: L('Vijayawada (NTR)', 'விஜயவாடா', 'विजयवाड़ा', 'విజయవాడ', 'ವಿಜಯವಾಡ', 'വിജയവാഡ', 'विजयवाडा', 'বিজয়ওয়াড়া', 'વિજયવાડા', 'ਵਿਜੈਵਾੜਾ') },
      { id: 'ap-tpt', lat: 13.6288, lng: 79.4192, name: L('Tirupati', 'திருப்பதி', 'तिरुपति', 'తిరుపతి', 'ತಿರುಪತಿ', 'തിരുപ്പതി', 'तिरुपती', 'তিরুপতি', 'તિરુપતિ', 'ਤਿਰੂਪਤੀ') },
      { id: 'ap-gnt', lat: 16.3067, lng: 80.4365, name: L('Guntur', 'குண்டூர்', 'गुंटूर', 'గుంటూరు', 'ಗುಂಟೂರು', 'ഗുണ്ടൂർ', 'गुंटूर', 'গুন্টুর', 'ગુંટુર', 'ਗੁੰਟੂਰ') },
    ],
  },
  {
    id: 'AR',
    type: 'state',
    name: L('Arunachal Pradesh', 'அருணாச்சலப் பிரதேசம்', 'अरुणाचल प्रदेश', 'అరుణాచల్ ప్రదేశ్', 'ಅರುಣಾಚಲ ಪ್ರದೇಶ', 'അരുണാചൽ പ്രദേശ്', 'अरुणाचल प्रदेश', 'অরুণাচল প্রদেশ', 'અરુણાચલ પ્રદેશ', 'ਅਰੁਣਾਚਲ ਪ੍ਰਦੇਸ਼'),
    districts: [
      { id: 'ar-ita', lat: 27.0844, lng: 93.6053, name: L('Itanagar (Papum Pare)', 'இட்டாநகர்', 'ईटानगर', 'ఇటానగర్', 'ಇಟಾನಗರ', 'ഇറ്റാനഗർ', 'इटानगर', 'ইটানগর', 'ઈટાનગર', 'ਈਟਾਨਗਰ') },
      { id: 'ar-twg', lat: 27.586, lng: 91.8594, name: L('Tawang', 'தவாங்', 'तवांग', 'తవాంగ్', 'ತವಾಂಗ್', 'തവാങ്', 'तवांग', 'তাওয়াং', 'તવાંગ', 'ਤਵਾਂਗ') },
    ],
  },
  {
    id: 'AS',
    type: 'state',
    name: L('Assam', 'அசாம்', 'असम', 'అసోం', 'ಅಸ್ಸಾಂ', 'അസം', 'आसाम', 'আসাম', 'આસામ', 'ਅਸਾਮ'),
    districts: [
      { id: 'as-ghy', lat: 26.1445, lng: 91.7362, name: L('Kamrup Metro (Guwahati)', 'குவஹாத்தி', 'गुवाहाटी', 'గువాహటి', 'ಗುವಾಹಟಿ', 'ഗുവാഹത്തി', 'गुवाहाटी', 'গুয়াহাটি', 'ગુવાહાટી', 'ਗੁਹਾਟੀ') },
      { id: 'as-dbr', lat: 27.4728, lng: 94.912, name: L('Dibrugarh', 'திப்ருகர்', 'डिब्रूगढ़', 'దిబ్రూగఢ్', 'ದಿಬ್ರುಗಢ್', 'ദിബ്രുഗഡ്', 'दिब्रुगड', 'ডিব্রুগড়', 'દિબ્રુગઢ', 'ਡਿਬਰੂਗੜ੍ਹ') },
      { id: 'as-slc', lat: 24.8333, lng: 92.7789, name: L('Cachar (Silchar)', 'சில்சார்', 'सिलचर', 'సిల్చర్', 'ಸಿಲ್ಚಾರ್', 'സിൽച്ചാർ', 'सिलचर', 'শিলচর', 'સિલચર', 'ਸਿਲਚਰ') },
    ],
  },
  {
    id: 'BR',
    type: 'state',
    name: L('Bihar', 'பீகார்', 'बिहार', 'బీహార్', 'ಬಿಹಾರ', 'ബീഹാർ', 'बिहार', 'বিহার', 'બિહાર', 'ਬਿਹਾਰ'),
    districts: [
      { id: 'br-pat', lat: 25.5941, lng: 85.1376, name: L('Patna', 'பாட்னா', 'पटना', 'పాట్నా', 'ಪಾಟ್ನಾ', 'പട്ന', 'पाटणा', 'পাটনা', 'પટના', 'ਪਟਨਾ') },
      { id: 'br-gya', lat: 24.7914, lng: 85.0002, name: L('Gaya', 'கயா', 'गया', 'గయ', 'ಗಯಾ', 'ഗയ', 'गया', 'গয়া', 'ગયા', 'ਗਯਾ') },
      { id: 'br-muz', lat: 26.1209, lng: 85.3647, name: L('Muzaffarpur', 'முசாபர்பூர்', 'मुजफ्फरपुर', 'ముజఫర్‌పూర్', 'ಮುಜಫರ್‌ಪುರ', 'മുസാഫർപൂർ', 'मुजफ्फरपूर', 'মুজাফফরপুর', 'મુઝફ્ફરપુર', 'ਮੁਜ਼ੱਫਰਪੁਰ') },
      { id: 'br-bgp', lat: 25.2425, lng: 86.9842, name: L('Bhagalpur', 'பாகல்பூர்', 'भागलपुर', 'భాగల్‌పూర్', 'ಭಾಗಲ್ಪುರ', 'ഭാഗൽപൂർ', 'भागलपूर', 'ভাগলপুর', 'ભાગલપુર', 'ਭਾਗਲਪੁਰ') },
    ],
  },
  {
    id: 'CG',
    type: 'state',
    name: L('Chhattisgarh', 'சத்தீஸ்கர்', 'छत्तीसगढ़', 'ఛత్తీస్‌గఢ్', 'ಛತ್ತೀಸ್‌ಗಢ', 'ഛത്തീസ്ഗഢ്', 'छत्तीसगड', 'ছত্তিশগড়', 'છત્તીસગઢ', 'ਛੱਤੀਸਗੜ੍ਹ'),
    districts: [
      { id: 'cg-rpr', lat: 21.2514, lng: 81.6296, name: L('Raipur', 'ராய்ப்பூர்', 'रायपुर', 'రాయ్‌పూర్', 'ರಾಯ್‌ಪುರ', 'റായ്പൂർ', 'रायपूर', 'রায়পুর', 'રાયપુર', 'ਰਾਏਪੁਰ') },
      { id: 'cg-bsp', lat: 22.0797, lng: 82.1409, name: L('Bilaspur', 'பிலாஸ்பூர்', 'बिलासपुर', 'బిలాస్‌పూర్', 'ಬಿಲಾಸ್‌ಪುರ', 'ബിലാസ്പൂർ', 'बिलासपूर', 'বিলাসপুর', 'બિલાસપુર', 'ਬਿਲਾਸਪੁਰ') },
      { id: 'cg-drg', lat: 21.1904, lng: 81.2849, name: L('Durg', 'துர்க்', 'दुर्ग', 'దుర్గ్', 'ದುರ್ಗ್', 'ദുർഗ്', 'दुर्ग', 'দুর্গ', 'દુર્ગ', 'ਦੁਰਗ') },
    ],
  },
  {
    id: 'GA',
    type: 'state',
    name: L('Goa', 'கோவா', 'गोवा', 'గోవా', 'ಗೋವಾ', 'ഗോവ', 'गोवा', 'গোয়া', 'ગોવા', 'ਗੋਆ'),
    districts: [
      { id: 'ga-nga', lat: 15.4909, lng: 73.8278, name: L('North Goa (Panaji)', 'வட கோவா', 'उत्तरी गोवा', 'ఉత్తర గోవా', 'ಉತ್ತರ ಗೋವಾ', 'വടക്കൻ ഗോവ', 'उत्तर गोवा', 'উত্তর গোয়া', 'ઉત્તર ગોવા', 'ਉੱਤਰੀ ਗੋਆ') },
      { id: 'ga-sga', lat: 15.2832, lng: 73.9862, name: L('South Goa (Margao)', 'தென் கோவா', 'दक्षिणी गोवा', 'దక్షిణ గోవా', 'ದಕ್ಷಿಣ ಗೋವಾ', 'തെക്കൻ ഗോവ', 'दक्षिण गोवा', 'দক্ষিণ গোয়া', 'દક્ષિણ ગોવા', 'ਦੱਖਣੀ ਗੋਆ') },
    ],
  },
  {
    id: 'GJ',
    type: 'state',
    name: L('Gujarat', 'குஜராத்', 'गुजरात', 'గుజరాత్', 'ಗುಜರಾತ್', 'ഗുജറാത്ത്', 'गुजरात', 'গুজরাট', 'ગુજરાત', 'ਗੁਜਰਾਤ'),
    districts: [
      { id: 'gj-amd', lat: 23.0225, lng: 72.5714, name: L('Ahmedabad', 'அகமதாபாத்', 'अहमदाबाद', 'అహ్మదాబాద్', 'ಅಹಮದಾಬಾದ್', 'അഹമ്മദാബാദ്', 'अहमदाबाद', 'আহমেদাবাদ', 'અમદાવાદ', 'ਅਹਿਮਦਾਬਾਦ') },
      { id: 'gj-srt', lat: 21.1702, lng: 72.8311, name: L('Surat', 'சூரத்', 'सूरत', 'సూరత్', 'ಸೂರತ್', 'സൂറത്ത്', 'सुरत', 'সুরাট', 'સુરત', 'ਸੂਰਤ') },
      { id: 'gj-vdr', lat: 22.3072, lng: 73.1812, name: L('Vadodara', 'வதோதரா', 'वडोदरा', 'వడోదర', 'ವಡೋದರಾ', 'വഡോദര', 'वडोदरा', 'ভদোদরা', 'વડોદરા', 'ਵਡੋਦਰਾ') },
      { id: 'gj-rjt', lat: 22.3039, lng: 70.8022, name: L('Rajkot', 'ராஜ்கோட்', 'राजकोट', 'రాజ్‌కోట్', 'ರಾಜ್‌ಕೋಟ್', 'രാജ്‌കോട്ട്', 'राजकोट', 'রাজকোট', 'રાજકોટ', 'ਰਾਜਕੋਟ') },
    ],
  },
  {
    id: 'HR',
    type: 'state',
    name: L('Haryana', 'ஹரியானா', 'हरियाणा', 'హర్యానా', 'ಹರಿಯಾಣ', 'ഹരിയാന', 'हरियाणा', 'হরিয়ানা', 'હરિયાણા', 'ਹਰਿਆਣਾ'),
    districts: [
      { id: 'hr-ggn', lat: 28.4595, lng: 77.0266, name: L('Gurugram', 'குருகிராம்', 'गुरुग्राम', 'గురుగ్రామ్', 'ಗುರುಗ್ರಾಮ್', 'ഗുരുഗ്രാം', 'गुरुग्राम', 'গুরুগ্রাম', 'ગુરુગ્રામ', 'ਗੁਰੂਗ੍ਰਾਮ') },
      { id: 'hr-fbd', lat: 28.4089, lng: 77.3178, name: L('Faridabad', 'பரிதாபாத்', 'फरीदाबाद', 'ఫరీదాబాద్', 'ಫರಿದಾಬಾದ್', 'ഫരീദാബാദ്', 'फरीदाबाद', 'ফরিদাবাদ', 'ફરીદાબાદ', 'ਫਰੀਦਾਬਾਦ') },
      { id: 'hr-knl', lat: 29.6857, lng: 76.9905, name: L('Karnal', 'கர்னால்', 'करनाल', 'కర్నాల్', 'ಕರ್ನಾಲ್', 'കർണാൽ', 'कर्नाल', 'কার্নাল', 'કરનાલ', 'ਕਰਨਾਲ') },
    ],
  },
  {
    id: 'HP',
    type: 'state',
    name: L('Himachal Pradesh', 'இமாச்சலப் பிரதேசம்', 'हिमाचल प्रदेश', 'హిమాచల్ ప్రదేశ్', 'ಹಿಮಾಚಲ ಪ್ರದೇಶ', 'ഹിമാചൽ പ്രദേശ്', 'हिमाचल प्रदेश', 'হিমাচল প্রদেশ', 'હિમાચલ પ્રદેશ', 'ਹਿਮਾਚਲ ਪ੍ਰਦੇਸ਼'),
    districts: [
      { id: 'hp-sml', lat: 31.1048, lng: 77.1734, name: L('Shimla', 'சிம்லா', 'शिमला', 'సిమ్లా', 'ಶಿಮ್ಲಾ', 'ഷിംല', 'शिमला', 'শিমলা', 'શિમલા', 'ਸ਼ਿਮਲਾ') },
      { id: 'hp-kng', lat: 32.0998, lng: 76.2691, name: L('Kangra', 'காங்கரா', 'कांगड़ा', 'కాంగ్రా', 'ಕಾಂಗ್ರಾ', 'കാംഗ്ര', 'कांगडा', 'কাংড়া', 'કાંગડા', 'ਕਾਂਗੜਾ') },
      { id: 'hp-mnd', lat: 31.7087, lng: 76.932, name: L('Mandi', 'மண்டி', 'मंडी', 'మండి', 'ಮಂಡಿ', 'മണ്ഡി', 'मंडी', 'মান্ডি', 'મંડી', 'ਮੰਡੀ') },
    ],
  },
  {
    id: 'JH',
    type: 'state',
    name: L('Jharkhand', 'ஜார்க்கண்ட்', 'झारखंड', 'జార్ఖండ్', 'ಜಾರ್ಖಂಡ್', 'ജാർഖണ്ഡ്', 'झारखंड', 'ঝাড়খণ্ড', 'ઝારખંડ', 'ਝਾਰਖੰਡ'),
    districts: [
      { id: 'jh-rnc', lat: 23.3441, lng: 85.3096, name: L('Ranchi', 'ராஞ்சி', 'रांची', 'రాంచీ', 'ರಾಂಚಿ', 'റാഞ്ചി', 'रांची', 'রাঁচি', 'રાંચી', 'ਰਾਂਚੀ') },
      { id: 'jh-jsr', lat: 22.8046, lng: 86.2029, name: L('East Singhbhum (Jamshedpur)', 'ஜம்ஷெட்பூர்', 'जमशेदपुर', 'జంషెడ్‌పూర్', 'ಜಮ್‌ಶೆಡ್‌ಪುರ', 'ജംഷഡ്‌പൂർ', 'जमशेदपूर', 'জামশেদপুর', 'જમશેદપુર', 'ਜਮਸ਼ੇਦਪੁਰ') },
      { id: 'jh-dhn', lat: 23.7957, lng: 86.4304, name: L('Dhanbad', 'தன்பாத்', 'धनबाद', 'ధన్‌బాద్', 'ಧನ್‌ಬಾದ್', 'ധൻബാദ്', 'धनबाद', 'ধানবাদ', 'ધનબાદ', 'ਧਨਬਾਦ') },
    ],
  },
  {
    id: 'KA',
    type: 'state',
    name: L('Karnataka', 'கர்நாடகா', 'कर्नाटक', 'కర్ణాటక', 'ಕರ್ನಾಟಕ', 'കർണാടക', 'कर्नाटक', 'কর্ণাটক', 'કર્ણાટક', 'ਕਰਨਾਟਕ'),
    districts: [
      { id: 'ka-blr', lat: 12.9716, lng: 77.5946, name: L('Bengaluru Urban', 'பெங்களூரு', 'बेंगलुरु', 'బెంగళూరు', 'ಬೆಂಗಳೂರು', 'ബെംഗളൂരു', 'बेंगळुरू', 'বেঙ্গালুরু', 'બેંગલુરુ', 'ਬੈਂਗਲੁਰੂ') },
      { id: 'ka-mys', lat: 12.2958, lng: 76.6394, name: L('Mysuru', 'மைசூரு', 'मैसूरु', 'మైసూరు', 'ಮೈಸೂರು', 'മൈസൂരു', 'म्हैसूर', 'মহীশূর', 'મૈસુર', 'ਮੈਸੂਰ') },
      { id: 'ka-mng', lat: 12.9141, lng: 74.856, name: L('Dakshina Kannada (Mangaluru)', 'மங்களூரு', 'मंगलुरु', 'మంగళూరు', 'ಮಂಗಳೂರು', 'മംഗളൂരു', 'मंगळुरू', 'ম্যাঙ্গালুরু', 'મેંગલુરુ', 'ਮੰਗਲੁਰੂ') },
      { id: 'ka-hbl', lat: 15.3647, lng: 75.124, name: L('Dharwad (Hubballi)', 'தார்வாட்', 'धारवाड़', 'ధార్వాడ్', 'ಧಾರವಾಡ', 'ധാർവാഡ്', 'धारवाड', 'ধারওয়াড়', 'ધારવાડ', 'ਧਾਰਵਾੜ') },
    ],
  },
  {
    id: 'KL',
    type: 'state',
    name: L('Kerala', 'கேரளா', 'केरल', 'కేరళ', 'ಕೇರಳ', 'കേരളം', 'केरळ', 'কেরালা', 'કેરળ', 'ਕੇਰਲਾ'),
    districts: [
      { id: 'kl-tvm', lat: 8.5241, lng: 76.9366, name: L('Thiruvananthapuram', 'திருவனந்தபுரம்', 'तिरुवनंतपुरम', 'తిరువనంతపురం', 'ತಿರುವನಂತಪುರಂ', 'തിരുവനന്തപുരം', 'तिरुवनंतपुरम', 'তিরুবনন্তপুরম', 'તિરુવનંતપુરમ', 'ਤਿਰੂਵਨੰਤਪੁਰਮ') },
      { id: 'kl-ekm', lat: 9.9312, lng: 76.2673, name: L('Ernakulam (Kochi)', 'எர்ணாகுளம்', 'एर्नाकुलम', 'ఎర్నాకుళం', 'ಎರ್ನಾಕುಲಂ', 'എറണാകുളം', 'एर्नाकुलम', 'এর্নাকুলাম', 'એર્નાકુલમ', 'ਏਰਨਾਕੁਲਮ') },
      { id: 'kl-kkd', lat: 11.2588, lng: 75.7804, name: L('Kozhikode', 'கோழிக்கோடு', 'कोझिकोड', 'కోజికోడ్', 'ಕೋಝಿಕ್ಕೋಡ್', 'കോഴിക്കോട്', 'कोझिकोड', 'কোঝিকোড়', 'કોઝિકોડ', 'ਕੋਝੀਕੋਡ') },
      { id: 'kl-pkd', lat: 10.7867, lng: 76.6548, name: L('Palakkad', 'பாலக்காடு', 'पलक्कड़', 'పాలక్కాడ్', 'ಪಾಲಕ್ಕಾಡ್', 'പാലക്കാട്', 'पलक्कड', 'পালক্কাদ', 'પાલક્કડ', 'ਪਲੱਕੜ') },
    ],
  },
  {
    id: 'MP',
    type: 'state',
    name: L('Madhya Pradesh', 'மத்தியப் பிரதேசம்', 'मध्य प्रदेश', 'మధ్యప్రదేశ్', 'ಮಧ್ಯಪ್ರದೇಶ', 'മധ്യപ്രദേശ്', 'मध्य प्रदेश', 'মধ্যপ্রদেশ', 'મધ્ય પ્રદેશ', 'ਮੱਧ ਪ੍ਰਦੇਸ਼'),
    districts: [
      { id: 'mp-bpl', lat: 23.2599, lng: 77.4126, name: L('Bhopal', 'போபால்', 'भोपाल', 'భోపాల్', 'ಭೋಪಾಲ್', 'ഭോപ്പാൽ', 'भोपाळ', 'ভোপাল', 'ભોપાલ', 'ਭੋਪਾਲ') },
      { id: 'mp-ind', lat: 22.7196, lng: 75.8577, name: L('Indore', 'இந்தூர்', 'इंदौर', 'ఇండోర్', 'ಇಂದೋರ್', 'ഇൻഡോർ', 'इंदूर', 'ইন্দোর', 'ઈન્દોર', 'ਇੰਦੌਰ') },
      { id: 'mp-jbp', lat: 23.1815, lng: 79.9864, name: L('Jabalpur', 'ஜபல்பூர்', 'जबलपुर', 'జబల్‌పూర్', 'ಜಬಲ್‌ಪುರ', 'ജബൽപൂർ', 'जबलपूर', 'জবলপুর', 'જબલપુર', 'ਜਬਲਪੁਰ') },
      { id: 'mp-gwl', lat: 26.2183, lng: 78.1828, name: L('Gwalior', 'குவாலியர்', 'ग्वालियर', 'గ్వాలియర్', 'ಗ್ವಾಲಿಯರ್', 'ഗ്വാളിയോർ', 'ग्वाल्हेर', 'গোয়ালিয়র', 'ગ્વાલિયર', 'ਗਵਾਲੀਅਰ') },
    ],
  },
  {
    id: 'MH',
    type: 'state',
    name: L('Maharashtra', 'மகாராஷ்டிரா', 'महाराष्ट्र', 'మహారాష్ట్ర', 'ಮಹಾರಾಷ್ಟ್ರ', 'മഹാരാഷ്ട്ര', 'महाराष्ट्र', 'মহারাষ্ট্র', 'મહારાષ્ટ્ર', 'ਮਹਾਰਾਸ਼ਟਰ'),
    districts: [
      { id: 'mh-bom', lat: 19.076, lng: 72.8777, name: L('Mumbai', 'மும்பை', 'मुंबई', 'ముంబై', 'ಮುಂಬೈ', 'മുംബൈ', 'मुंबई', 'মুম্বাই', 'મુંબઈ', 'ਮੁੰਬਈ') },
      { id: 'mh-pun', lat: 18.5204, lng: 73.8567, name: L('Pune', 'புனே', 'पुणे', 'పుణె', 'ಪುಣೆ', 'പൂനെ', 'पुणे', 'পুনে', 'પુણે', 'ਪੁਣੇ') },
      { id: 'mh-ngp', lat: 21.1458, lng: 79.0882, name: L('Nagpur', 'நாக்பூர்', 'नागपुर', 'నాగ్‌పూర్', 'ನಾಗ್ಪುರ', 'നാഗ്പൂർ', 'नागपूर', 'নাগপুর', 'નાગપુર', 'ਨਾਗਪੁਰ') },
      { id: 'mh-nsk', lat: 19.9975, lng: 73.7898, name: L('Nashik', 'நாசிக்', 'नाशिक', 'నాసిక్', 'ನಾಶಿಕ್', 'നാസിക്', 'नाशिक', 'নাসিক', 'નાસિક', 'ਨਾਸਿਕ') },
    ],
  },
  {
    id: 'MN',
    type: 'state',
    name: L('Manipur', 'மணிப்பூர்', 'मणिपुर', 'మణిపూర్', 'ಮಣಿಪುರ', 'മണിപ്പൂർ', 'मणिपूर', 'মণিপুর', 'મણિપુર', 'ਮਨੀਪੁਰ'),
    districts: [
      { id: 'mn-imp', lat: 24.817, lng: 93.9368, name: L('Imphal West', 'இம்பால் மேற்கு', 'इंफाल पश्चिम', 'ఇంఫాల్ వెస్ట్', 'ಇಂಫಾಲ್ ಪಶ್ಚಿಮ', 'ഇംഫാൽ വെസ്റ്റ്', 'इंफाळ पश्चिम', 'ইম্ফল পশ্চিম', 'ઇમ્ફાલ પશ્ચિમ', 'ਇੰਫਾਲ ਪੱਛਮੀ') },
      { id: 'mn-tbl', lat: 24.63, lng: 94.0, name: L('Thoubal', 'தௌபல்', 'थौबल', 'తౌబాల్', 'ತೌಬಾಲ್', 'തൗബാൽ', 'थौबल', 'থৌবাল', 'થૌબલ', 'ਥੌਬਲ') },
    ],
  },
  {
    id: 'ML',
    type: 'state',
    name: L('Meghalaya', 'மேகாலயா', 'मेघालय', 'మేఘాలయ', 'ಮೇಘಾಲಯ', 'മേഘാലയ', 'मेघालय', 'মেঘালয়', 'મેઘાલય', 'ਮੇਘਾਲਿਆ'),
    districts: [
      { id: 'ml-shl', lat: 25.5788, lng: 91.8933, name: L('East Khasi Hills (Shillong)', 'ஷில்லாங்', 'शिलांग', 'షిల్లాంగ్', 'ಶಿಲ್ಲಾಂಗ್', 'ഷില്ലോങ്', 'शिलाँग', 'শিলং', 'શિલોંગ', 'ਸ਼ਿਲਾਂਗ') },
      { id: 'ml-tur', lat: 25.5141, lng: 90.2032, name: L('West Garo Hills (Tura)', 'துரா', 'तुरा', 'తురా', 'ತುರಾ', 'തുറ', 'तुरा', 'তুরা', 'તુરા', 'ਤੁਰਾ') },
    ],
  },
  {
    id: 'MZ',
    type: 'state',
    name: L('Mizoram', 'மிசோரம்', 'मिजोरम', 'మిజోరం', 'ಮಿಜೋರಾಂ', 'മിസോറാം', 'मिझोरम', 'মিজোরাম', 'મિઝોરમ', 'ਮਿਜ਼ੋਰਮ'),
    districts: [
      { id: 'mz-aiz', lat: 23.7271, lng: 92.7176, name: L('Aizawl', 'ஐஸ்வால்', 'आइजोल', 'ఐజ్వాల్', 'ಐಜ್ವಾಲ್', 'ഐസ്വാൾ', 'ऐझॉल', 'আইজল', 'આઇઝોલ', 'ਆਈਜ਼ੋਲ') },
      { id: 'mz-lng', lat: 22.8856, lng: 92.7523, name: L('Lunglei', 'லுங்லெய்', 'लुंगलेई', 'లుంగ్లీ', 'ಲುಂಗ್ಲೀ', 'ലുങ്‌ലെയ്', 'लुंगलेई', 'লুংলেই', 'લુંગલેઈ', 'ਲੁੰਗਲੇਈ') },
    ],
  },
  {
    id: 'NL',
    type: 'state',
    name: L('Nagaland', 'நாகாலாந்து', 'नागालैंड', 'నాగాలాండ్', 'ನಾಗಾಲ್ಯಾಂಡ್', 'നാഗാലാൻഡ്', 'नागालँड', 'নাগালেণ্ড', 'નાગાલેન્ડ', 'ਨਾਗਾਲੈਂਡ'),
    districts: [
      { id: 'nl-khm', lat: 25.6751, lng: 94.1086, name: L('Kohima', 'கோஹிமா', 'कोहिमा', 'కోహిమా', 'ಕೊಹಿಮಾ', 'കൊഹിമ', 'कोहिमा', 'কোহিমা', 'કોહિમા', 'ਕੋਹਿਮਾ') },
      { id: 'nl-dmr', lat: 25.9091, lng: 93.7266, name: L('Dimapur', 'திமாப்பூர்', 'दीमापुर', 'దిమాపూర్', 'ದಿಮಾಪುರ', 'ദിമാപൂർ', 'दिमापूर', 'ডিমাপুর', 'દિમાપુર', 'ਦੀਮਾਪੁਰ') },
    ],
  },
  {
    id: 'OD',
    type: 'state',
    name: L('Odisha', 'ஒடிசா', 'ओडिशा', 'ఒడిశా', 'ಒಡಿಶಾ', 'ഒഡീഷ', 'ओडिशा', 'ওড়িশা', 'ઓડિશા', 'ਓਡੀਸ਼ਾ'),
    districts: [
      { id: 'od-bbs', lat: 20.2961, lng: 85.8245, name: L('Khordha (Bhubaneswar)', 'புவனேஸ்வர்', 'भुवनेश्वर', 'భువనేశ్వర్', 'ಭುವನೇಶ್ವರ', 'ഭുവനേശ്വർ', 'भुवनेश्वर', 'ভুবনেশ্বর', 'ભુવનેશ્વર', 'ਭੁਵਨੇਸ਼ਵਰ') },
      { id: 'od-ctc', lat: 20.4625, lng: 85.883, name: L('Cuttack', 'கட்டாக்', 'कटक', 'కటక్', 'ಕಟಕ್', 'കട്ടക്ക്', 'कटक', 'কটক', 'કટક', 'ਕਟਕ') },
      { id: 'od-puri', lat: 19.8135, lng: 85.8312, name: L('Puri', 'பூரி', 'पुरी', 'పూరి', 'ಪುರಿ', 'പുരി', 'पुरी', 'পুরী', 'પુરી', 'ਪੁਰੀ') },
    ],
  },
  {
    id: 'PB',
    type: 'state',
    name: L('Punjab', 'பஞ்சாப்', 'पंजाब', 'పంజాబ్', 'ಪಂಜಾಬ್', 'പഞ്ചാബ്', 'पंजाब', 'পাঞ্জাব', 'પંજાબ', 'ਪੰਜਾਬ'),
    districts: [
      { id: 'pb-ldh', lat: 30.901, lng: 75.8573, name: L('Ludhiana', 'லூதியானா', 'लुधियाना', 'లుధియానా', 'ಲುಧಿಯಾನ', 'ലുധിയാന', 'लुधियाना', 'লুধিয়ানা', 'લુધિયાણા', 'ਲੁਧਿਆਣਾ') },
      { id: 'pb-asr', lat: 31.634, lng: 74.8723, name: L('Amritsar', 'அமிர்தசரஸ்', 'अमृतसर', 'అమృత్‌సర్', 'ಅಮೃತಸರ', 'അമൃത്സർ', 'अमृतसर', 'অমৃতসর', 'અમૃતસર', 'ਅੰਮ੍ਰਿਤਸਰ') },
      { id: 'pb-jld', lat: 31.326, lng: 75.5762, name: L('Jalandhar', 'ஜலந்தர்', 'जालंधर', 'జలంధర్', 'ಜಲಂಧರ್', 'ജലന്ധർ', 'जालंधर', 'জালন্ধর', 'જલંધર', 'ਜਲੰਧਰ') },
    ],
  },
  {
    id: 'RJ',
    type: 'state',
    name: L('Rajasthan', 'ராஜஸ்தான்', 'राजस्थान', 'రాజస్థాన్', 'ರಾಜಸ್ಥಾನ', 'രാജസ്ഥാൻ', 'राजस्थान', 'রাজস্থান', 'રાજસ્થાન', 'ਰਾਜਸਥਾਨ'),
    districts: [
      { id: 'rj-jpr', lat: 26.9124, lng: 75.7873, name: L('Jaipur', 'ஜெய்ப்பூர்', 'जयपुर', 'జైపూర్', 'ಜೈಪುರ', 'ജയ്പൂർ', 'जयपूर', 'জয়পুর', 'જયપુર', 'ਜੈਪੁਰ') },
      { id: 'rj-jdp', lat: 26.2389, lng: 73.0243, name: L('Jodhpur', 'ஜோத்பூர்', 'जोधपुर', 'జోధ్‌పూర్', 'ಜೋಧ್‌ಪುರ', 'ജോധ്പൂർ', 'जोधपूर', 'যোধপুর', 'જોધપુર', 'ਜੋਧਪੁਰ') },
      { id: 'rj-udp', lat: 24.5854, lng: 73.7125, name: L('Udaipur', 'உதய்பூர்', 'उदयपुर', 'ఉదయ్‌పూర్', 'ಉದಯಪುರ', 'ഉദയ്പൂർ', 'उदयपूर', 'উদয়পুর', 'ઉદયપુર', 'ਉਦੈਪੁਰ') },
    ],
  },
  {
    id: 'SK',
    type: 'state',
    name: L('Sikkim', 'சிக்கிம்', 'सिक्किम', 'సిక్కిం', 'ಸಿಕ್ಕಿಂ', 'സിക്കിം', 'सिक्कीम', 'সিকিম', 'સિક્કિમ', 'ਸਿੱਕਮ'),
    districts: [
      { id: 'sk-gtg', lat: 27.3314, lng: 88.6138, name: L('Gangtok', 'காங்டாக்', 'गंगटोक', 'గ్యాంగ్‌టక్', 'ಗ್ಯಾಂಗ್ಟಕ್', 'ഗാംഗ്‌ടോക്ക്', 'गंगटोक', 'গ্যাংটক', 'ગંગટોક', 'ਗੰਗਟੋਕ') },
      { id: 'sk-nmc', lat: 27.167, lng: 88.3652, name: L('Namchi', 'நம்ச்சி', 'नामची', 'నామ్చి', 'ನಾಮ್ಚಿ', 'നാംചി', 'नामची', 'নামচি', 'નામચી', 'ਨਾਮਚੀ') },
    ],
  },
  {
    id: 'TN',
    type: 'state',
    name: L('Tamil Nadu', 'தமிழ்நாடு', 'तमिलनाडु', 'తమిళనాడు', 'ತಮಿಳುನಾಡು', 'തമിഴ്‌നാട്', 'तामिळनाडू', 'তামিলনাড়ু', 'તમિલનાડુ', 'ਤਮਿਲਨਾਡੂ'),
    districts: [
      { id: 'tn-ari', lat: 11.1401, lng: 79.0786, name: { en: 'Ariyalur', ta: 'அரியலூர்', hi: 'अरियालुर' } },
      { id: 'tn-cgl', lat: 12.6918, lng: 79.9756, name: { en: 'Chengalpattu', ta: 'செங்கல்பட்டு', hi: 'चेंगलपट्टू' } },
      { id: 'tn-maa', lat: 13.0827, lng: 80.2707, name: L('Chennai', 'சென்னை', 'चेन्नई', 'చెన్నై', 'ಚೆನ್ನೈ', 'ചെന്നൈ', 'चेन्नई', 'চেন্নাই', 'ચેન્નઈ', 'ਚੇਨਈ') },
      { id: 'tn-cbe', lat: 11.0168, lng: 76.9558, name: L('Coimbatore', 'கோயம்புத்தூர்', 'कोयंबटूर', 'కోయంబత్తూర్', 'ಕೊಯಂಬತ್ತೂರು', 'കോയമ്പത്തൂർ', 'कोईम्बतूर', 'কোয়েম্বাটোর', 'કોઈમ્બતુર', 'ਕੋਇੰਬਟੂਰ') },
      { id: 'tn-cud', lat: 11.748, lng: 79.7714, name: { en: 'Cuddalore', ta: 'கடலூர்', hi: 'कुड्डालोर' } },
      { id: 'tn-dpi', lat: 12.1211, lng: 78.1582, name: { en: 'Dharmapuri', ta: 'தருமபுரி', hi: 'धर्मपुरी' } },
      { id: 'tn-dgl', lat: 10.3673, lng: 77.9803, name: { en: 'Dindigul', ta: 'திண்டுக்கல்', hi: 'डिंडीगुल' } },
      { id: 'tn-erd', lat: 11.341, lng: 77.7172, name: { en: 'Erode', ta: 'ஈரோடு', hi: 'इरोड' } },
      { id: 'tn-klk', lat: 11.7384, lng: 78.9639, name: { en: 'Kallakurichi', ta: 'கள்ளக்குறிச்சி', hi: 'कल्लाकुरिची' } },
      { id: 'tn-kpm', lat: 12.8342, lng: 79.7036, name: { en: 'Kanchipuram', ta: 'காஞ்சிபுரம்', hi: 'कांचीपुरम' } },
      { id: 'tn-kni', lat: 8.0883, lng: 77.5385, name: { en: 'Kanniyakumari', ta: 'கன்னியாகுமரி', hi: 'कन्याकुमारी' } },
      { id: 'tn-krr', lat: 10.9601, lng: 78.0766, name: { en: 'Karur', ta: 'கரூர்', hi: 'करूर' } },
      { id: 'tn-kgi', lat: 12.5186, lng: 78.2137, name: { en: 'Krishnagiri', ta: 'கிருஷ்ணகிரி', hi: 'कृष्णागिरि' } },
      { id: 'tn-mdu', lat: 9.9252, lng: 78.1198, name: L('Madurai', 'மதுரை', 'मदुरै', 'మదురై', 'ಮಧುರೈ', 'മധുര', 'मदुराई', 'মাদুরাই', 'મદુરાઈ', 'ਮਦੁਰਾਈ') },
      { id: 'tn-myl', lat: 11.1018, lng: 79.6524, name: { en: 'Mayiladuthurai', ta: 'மயிலாடுதுறை', hi: 'मयिलाडुथुराई' } },
      { id: 'tn-ngt', lat: 10.7672, lng: 79.8449, name: { en: 'Nagapattinam', ta: 'நாகப்பட்டினம்', hi: 'नागपट्टिनम' } },
      { id: 'tn-nmk', lat: 11.2189, lng: 78.1674, name: { en: 'Namakkal', ta: 'நாமக்கல்', hi: 'नामक्कल' } },
      { id: 'tn-nlg', lat: 11.4102, lng: 76.695, name: { en: 'Nilgiris', ta: 'நீலகிரி', hi: 'नीलगिरी' } },
      { id: 'tn-pbl', lat: 11.2342, lng: 78.8807, name: { en: 'Perambalur', ta: 'பெரம்பலூர்', hi: 'पेरंबलूर' } },
      { id: 'tn-pdk', lat: 10.3833, lng: 78.8001, name: { en: 'Pudukkottai', ta: 'புதுக்கோட்டை', hi: 'पुदुक्कोट्टई' } },
      { id: 'tn-rmd', lat: 9.3639, lng: 78.8395, name: { en: 'Ramanathapuram', ta: 'இராமநாதபுரம்', hi: 'रामनाथपुरम' } },
      { id: 'tn-rnp', lat: 12.927, lng: 79.333, name: { en: 'Ranipet', ta: 'ராணிப்பேட்டை', hi: 'रानीपेट' } },
      { id: 'tn-slm', lat: 11.6643, lng: 78.146, name: L('Salem', 'சேலம்', 'सेलम', 'సేలం', 'ಸೇಲಂ', 'സേലം', 'सेलम', 'সালেম', 'સેલમ', 'ਸੇਲਮ') },
      { id: 'tn-svg', lat: 9.8433, lng: 78.4809, name: { en: 'Sivaganga', ta: 'சிவகங்கை', hi: 'शिवगंगा' } },
      { id: 'tn-tnk', lat: 8.9594, lng: 77.3161, name: { en: 'Tenkasi', ta: 'தென்காசி', hi: 'तेनकासी' } },
      { id: 'tn-tnj', lat: 10.787, lng: 79.1378, name: L('Thanjavur', 'தஞ்சாவூர்', 'तंजावुर', 'తంజావూరు', 'ತಂಜಾವೂರು', 'തഞ്ചാവൂർ', 'तंजावर', 'তাঞ্জাভুর', 'તંજાવુર', 'ਤੰਜਾਵੁਰ') },
      { id: 'tn-thn', lat: 10.0104, lng: 77.4768, name: { en: 'Theni', ta: 'தேனி', hi: 'थेनी' } },
      { id: 'tn-tut', lat: 8.7642, lng: 78.1348, name: { en: 'Thoothukudi', ta: 'தூத்துக்குடி', hi: 'तूतुकुडी' } },
      { id: 'tn-try', lat: 10.7905, lng: 78.7047, name: L('Tiruchirappalli', 'திருச்சிராப்பள்ளி', 'तिरुचिरापल्ली', 'తిరుచిరాపల్లి', 'ತಿರುಚಿರಾಪಳ್ಳಿ', 'തിരുച്ചിറപ്പള്ളി', 'तिरुचिरापल्ली', 'তিরুচিরাপল্লি', 'તિરુચિરાપલ્લી', 'ਤਿਰੂਚਿਰਾਪੱਲੀ') },
      { id: 'tn-tnv', lat: 8.7139, lng: 77.7567, name: { en: 'Tirunelveli', ta: 'திருநெல்வேலி', hi: 'तिरुनेलवेली' } },
      { id: 'tn-tpt', lat: 12.495, lng: 78.5678, name: { en: 'Tirupathur', ta: 'திருப்பத்தூர்', hi: 'तिरुप्पत्तूर' } },
      { id: 'tn-tpr', lat: 11.1085, lng: 77.3411, name: { en: 'Tiruppur', ta: 'திருப்பூர்', hi: 'तिरुपुर' } },
      { id: 'tn-trl', lat: 13.1439, lng: 79.9089, name: { en: 'Tiruvallur', ta: 'திருவள்ளூர்', hi: 'तिरुवल्लुर' } },
      { id: 'tn-tvm', lat: 12.2253, lng: 79.0747, name: { en: 'Tiruvannamalai', ta: 'திருவண்ணாமலை', hi: 'तिरुवन्नमलाई' } },
      { id: 'tn-tvr', lat: 10.7727, lng: 79.6368, name: { en: 'Tiruvarur', ta: 'திருவாரூர்', hi: 'तिरुवारुर' } },
      { id: 'tn-vlr', lat: 12.9165, lng: 79.1325, name: { en: 'Vellore', ta: 'வேலூர்', hi: 'वेल्लोर' } },
      { id: 'tn-vpm', lat: 11.9401, lng: 79.4861, name: { en: 'Villupuram', ta: 'விழுப்புரம்', hi: 'विल्लुपुरम' } },
      { id: 'tn-vnr', lat: 9.568, lng: 77.9624, name: { en: 'Virudhunagar', ta: 'விருதுநகர்', hi: 'विरुधुनगर' } },
    ],
  },
  {
    id: 'TS',
    type: 'state',
    name: L('Telangana', 'தெலங்கானா', 'तेलंगाना', 'తెలంగాణ', 'ತೆಲಂಗಾಣ', 'തെലങ്കാന', 'तेलंगणा', 'তেলেঙ্গানা', 'તેલંગાણા', 'ਤੇਲੰਗਾਨਾ'),
    districts: [
      { id: 'ts-hyd', lat: 17.385, lng: 78.4867, name: L('Hyderabad', 'ஹைதராபாத்', 'हैदराबाद', 'హైదరాబాద్', 'ಹೈದರಾಬಾದ್', 'ഹൈദരാബാദ്', 'हैदराबाद', 'হায়দ্রাবাদ', 'હૈદરાબાદ', 'ਹੈਦਰਾਬਾਦ') },
      { id: 'ts-wgl', lat: 17.9689, lng: 79.5941, name: L('Warangal', 'வாரங்கல்', 'वारंगल', 'వరంగల్', 'ವಾರಂಗಲ್', 'വാറംഗൽ', 'वारंगळ', 'ওয়ারঙ্গল', 'વારંગલ', 'ਵਾਰੰਗਲ') },
      { id: 'ts-nzb', lat: 18.6725, lng: 78.0941, name: L('Nizamabad', 'நிஜாமாபாத்', 'निजामाबाद', 'నిజామాబాద్', 'ನಿಜಾಮಾಬಾದ್', 'നിസാമാബാദ്', 'निजामाबाद', 'নিজামাবাদ', 'નિઝામાબાદ', 'ਨਿਜ਼ਾਮਾਬਾਦ') },
    ],
  },
  {
    id: 'TR',
    type: 'state',
    name: L('Tripura', 'திரிபுரா', 'त्रिपुरा', 'త్రిపుర', 'ತ್ರಿಪುರಾ', 'ത്രിപുര', 'त्रिपुरा', 'ত্রিপুরা', 'ત્રિપુરા', 'ਤ੍ਰਿਪੁਰਾ'),
    districts: [
      { id: 'tr-agt', lat: 23.8315, lng: 91.2868, name: L('West Tripura (Agartala)', 'அகர்தலா', 'अगरतला', 'అగర్తలా', 'ಅಗರ್ತಲಾ', 'അഗർത്തല', 'अगरतला', 'আগরতলা', 'અગરતલા', 'ਅਗਰਤਲਾ') },
      { id: 'tr-udp', lat: 23.533, lng: 91.484, name: L('Gomati (Udaipur)', 'உதய்பூர் (திரிபுரா)', 'उदयपुर (त्रिपुरा)', 'ఉదయ్‌పూర్ (త్రిపుర)', 'ಉದಯಪುರ (ತ್ರಿಪುರಾ)', 'ഉദയ്പൂർ (ത്രിപുര)', 'उदयपूर (त्रिपुरा)', 'উদয়পুর (ত্রিপুরা)', 'ઉદયપુર (ત્રિપુરા)', 'ਉਦੈਪੁਰ (ਤ੍ਰਿਪੁਰਾ)') },
    ],
  },
  {
    id: 'UP',
    type: 'state',
    name: L('Uttar Pradesh', 'உத்தரப் பிரதேசம்', 'उत्तर प्रदेश', 'ఉత్తర ప్రదేశ్', 'ಉತ್ತರ ಪ್ರದೇಶ', 'ഉത്തർപ്രദേശ്', 'उत्तर प्रदेश', 'উত্তরপ্রদেশ', 'ઉત્તર પ્રદેશ', 'ਉੱਤਰ ਪ੍ਰਦੇਸ਼'),
    districts: [
      { id: 'up-lko', lat: 26.8467, lng: 80.9462, name: L('Lucknow', 'லக்னோ', 'लखनऊ', 'లక్నో', 'ಲಕ್ನೋ', 'ലഖ്‌നൗ', 'लखनौ', 'লখনউ', 'લખનૌ', 'ਲਖਨਊ') },
      { id: 'up-vns', lat: 25.3176, lng: 82.9739, name: L('Varanasi', 'வாரணாசி', 'वाराणसी', 'వారణాసి', 'ವಾರಣಾಸಿ', 'വാരണാസി', 'वाराणसी', 'বারাণসী', 'વારાણસી', 'ਵਾਰਾਣਸੀ') },
      { id: 'up-knp', lat: 26.4499, lng: 80.3319, name: L('Kanpur Nagar', 'கான்பூர்', 'कानपुर', 'కాన్పూర్', 'ಕಾನ್ಪುರ', 'കാൺപൂർ', 'कानपूर', 'কানপুর', 'કાનપુર', 'ਕਾਨਪੁਰ') },
      { id: 'up-agr', lat: 27.1767, lng: 78.0081, name: L('Agra', 'ஆக்ரா', 'आगरा', 'ఆగ్రా', 'ಆಗ್ರಾ', 'ആഗ്ര', 'आग्रा', 'আগ্রা', 'આગ્રા', 'ਆਗਰਾ') },
    ],
  },
  {
    id: 'UK',
    type: 'state',
    name: L('Uttarakhand', 'உத்தராகண்ட்', 'उत्तराखंड', 'ఉత్తరాఖండ్', 'ಉತ್ತರಾಖಂಡ', 'ഉത്തരാഖണ്ഡ്', 'उत्तराखंड', 'উত্তরাখণ্ড', 'ઉત્તરાખંડ', 'ਉੱਤਰਾਖੰਡ'),
    districts: [
      { id: 'uk-ddn', lat: 30.3165, lng: 78.0322, name: L('Dehradun', 'டேராடூன்', 'देहरादून', 'డెహ్రాడూన్', 'ಡೆಹ್ರಾಡೂನ್', 'ഡെറാഡൂൺ', 'डेहराडून', 'দেরাদুন', 'દેહરાદૂન', 'ਦੇਹਰਾਦੂਨ') },
      { id: 'uk-hdw', lat: 29.9457, lng: 78.1642, name: L('Haridwar', 'ஹரித்வார்', 'हरिद्वार', 'హరిద్వార్', 'ಹರಿದ್ವಾರ', 'ഹരിദ്വാർ', 'हरिद्वार', 'হরিদ্বার', 'હરિદ્વાર', 'ਹਰਿਦੁਆਰ') },
      { id: 'uk-ntl', lat: 29.3919, lng: 79.4542, name: L('Nainital', 'நைனிடால்', 'नैनीताल', 'నైనిటాల్', 'ನೈನಿತಾಲ್', 'നൈനിറ്റാൾ', 'नैनिताल', 'নৈনিতাল', 'નૈનીતાલ', 'ਨੈਨੀਤਾਲ') },
    ],
  },
  {
    id: 'WB',
    type: 'state',
    name: L('West Bengal', 'மேற்கு வங்காளம்', 'पश्चिम बंगाल', 'పశ్చిమ బెంగాల్', 'ಪಶ್ಚಿಮ ಬಂಗಾಳ', 'പശ്ചിമ ബംഗാൾ', 'पश्चिम बंगाल', 'পশ্চিমবঙ্গ', 'પશ્ચિમ બંગાળ', 'ਪੱਛਮੀ ਬੰਗਾਲ'),
    districts: [
      { id: 'wb-ccu', lat: 22.5726, lng: 88.3639, name: L('Kolkata', 'கொல்கத்தா', 'कोलकाता', 'కోల్‌కతా', 'ಕೋಲ್ಕತ್ತಾ', 'കൊൽക്കത്ത', 'कोलकाता', 'কলকাতা', 'કોલકાતા', 'ਕੋਲਕਾਤਾ') },
      { id: 'wb-hwg', lat: 22.5958, lng: 88.2636, name: L('Howrah', 'ஹவுரா', 'हावड़ा', 'హౌరా', 'ಹೌರಾ', 'ഹൗറ', 'हावडा', 'হাওড়া', 'હાવડા', 'ਹਾਵੜਾ') },
      { id: 'wb-djl', lat: 27.041, lng: 88.2663, name: L('Darjeeling', 'டார்ஜிலிங்', 'दार्जिलिंग', 'డార్జిలింగ్', 'ಡಾರ್ಜಿಲಿಂಗ್', 'ഡാർജിലിംഗ്', 'दार्जिलिंग', 'দার্জিলিং', 'દાર્જિલિંગ', 'ਦਾਰਜੀਲਿੰਗ') },
    ],
  },
  {
    id: 'AN',
    type: 'ut',
    name: L('Andaman and Nicobar Islands', 'அந்தமான் நிக்கோபார் தீவுகள்', 'अंडमान और निकोबार द्वीप', 'అండమాన్ నికోబార్ దీవులు', 'ಅಂಡಮಾನ್ ಮತ್ತು ನಿಕೋಬಾರ್ ದ್ವೀಪಗಳು', 'ആൻഡമാൻ നിക്കോബാർ ദ്വീപുകൾ', 'अंदमान आणि निकोबार बेटे', 'আন্দামান ও নিকোবর দ্বীপপুঞ্জ', 'આંદામાન અને નિકોબાર ટાપુઓ', 'ਅੰਡੇਮਾਨ ਅਤੇ ਨਿਕੋਬਾਰ ਟਾਪੂ'),
    districts: [
      { id: 'an-pbl', lat: 11.6234, lng: 92.7265, name: L('South Andaman (Port Blair)', 'போர்ட் பிளேயர்', 'पोर्ट ब्लेयर', 'పోర్ట్ బ్లెయిర్', 'ಪೋರ್ಟ್ ಬ್ಲೇರ್', 'പോർട്ട് ബ്ലെയർ', 'पोर्ट ब्लेअर', 'পোর্ট ব্লেয়ার', 'પોર્ટ બ્લેયર', 'ਪੋਰਟ ਬਲੇਅਰ') },
    ],
  },
  {
    id: 'CH',
    type: 'ut',
    name: L('Chandigarh', 'சண்டிகர்', 'चंडीगढ़', 'చండీగఢ్', 'ಚಂಡೀಗಢ', 'ചണ്ഡീഗഢ്', 'चंदीगड', 'চণ্ডীগড়', 'ચંદીગઢ', 'ਚੰਡੀਗੜ੍ਹ'),
    districts: [
      { id: 'ch-chd', lat: 30.7333, lng: 76.7794, name: L('Chandigarh', 'சண்டிகர்', 'चंडीगढ़', 'చండీగఢ్', 'ಚಂಡೀಗಢ', 'ചണ്ഡീഗഢ്', 'चंदीगड', 'চণ্ডীগড়', 'ચંદીગઢ', 'ਚੰਡੀਗੜ੍ਹ') },
    ],
  },
  {
    id: 'DN',
    type: 'ut',
    name: L('Dadra and Nagar Haveli and Daman and Diu', 'தாத்ரா நகர் ஹவேலி மற்றும் தாமன் தியூ', 'दादरा और नगर हवेली और दमन और दीव', 'దాద్రా నగర్ హవేలి మరియు డామన్ డయ్యూ', 'ದಾದ್ರಾ ಮತ್ತು ನಗರ ಹವೇಲಿ ಮತ್ತು ದಮನ್ ಮತ್ತು ದಿಯು', 'ദാദ്ര നഗർ ഹവേലി, ദാമൻ ദിയു', 'दादरा व नगर हवेली आणि दमण व दीव', 'দাদরা ও নগর হাভেলি এবং দমন ও দিউ', 'દાદરા અને નગર હવેલી અને દમણ અને દીવ', 'ਦਾਦਰਾ ਅਤੇ ਨਗਰ ਹਵੇਲੀ ਅਤੇ ਦਮਨ ਅਤੇ ਦੀਵ'),
    districts: [
      { id: 'dn-dmn', lat: 20.3974, lng: 72.8328, name: L('Daman', 'தாமன்', 'दमन', 'డామన్', 'ದಮನ್', 'ദാമൻ', 'दमण', 'দমন', 'દમણ', 'ਦਮਨ') },
      { id: 'dn-slv', lat: 20.2734, lng: 73.0193, name: L('Dadra and Nagar Haveli (Silvassa)', 'சில்வாசா', 'सिलवासा', 'సిల్వాసా', 'ಸಿಲ್ವಾಸಾ', 'സിൽവാസ്സ', 'सिल्वासा', 'সিলভাসা', 'સિલવાસા', 'ਸਿਲਵਾਸਾ') },
    ],
  },
  {
    id: 'DL',
    type: 'ut',
    name: L('Delhi', 'டெல்லி', 'दिल्ली', 'ఢిల్లీ', 'ದೆಹಲಿ', 'ഡൽഹി', 'दिल्ली', 'দিল্লি', 'દિલ્હી', 'ਦਿੱਲੀ'),
    districts: [
      { id: 'dl-ndl', lat: 28.6139, lng: 77.209, name: L('New Delhi', 'புது டெல்லி', 'नई दिल्ली', 'న్యూఢిల్లీ', 'ನವದೆಹಲಿ', 'ന്യൂഡൽഹി', 'नवी दिल्ली', 'নয়াদিল্লি', 'નવી દિલ્હી', 'ਨਵੀਂ ਦਿੱਲੀ') },
      { id: 'dl-edl', lat: 28.628, lng: 77.295, name: L('East Delhi', 'கிழக்கு டெல்லி', 'पूर्वी दिल्ली', 'తూర్పు ఢిల్లీ', 'ಪೂರ್ವ ದೆಹಲಿ', 'കിഴക്കൻ ഡൽഹി', 'पूर्व दिल्ली', 'পূর্ব দিল্লি', 'પૂર્વ દિલ્હી', 'ਪੂਰਬੀ ਦਿੱਲੀ') },
    ],
  },
  {
    id: 'JK',
    type: 'ut',
    name: L('Jammu and Kashmir', 'ஜம்மு காஷ்மீர்', 'जम्मू और कश्मीर', 'జమ్మూ కాశ్మీర్', 'ಜಮ್ಮು ಮತ್ತು ಕಾಶ್ಮೀರ', 'ജമ്മു കശ്മീർ', 'जम्मू आणि काश्मीर', 'জম্মু ও কাশ্মীর', 'જમ્મુ અને કાશ્મીર', 'ਜੰਮੂ ਅਤੇ ਕਸ਼ਮੀਰ'),
    districts: [
      { id: 'jk-sgr', lat: 34.0837, lng: 74.7973, name: L('Srinagar', 'ஸ்ரீநகர்', 'श्रीनगर', 'శ్రీనగర్', 'ಶ್ರೀನಗರ', 'ശ്രീനഗർ', 'श्रीनगर', 'শ্রীনগর', 'શ્રીનગર', 'ਸ੍ਰੀਨਗਰ') },
      { id: 'jk-jmu', lat: 32.7266, lng: 74.857, name: L('Jammu', 'ஜம்மு', 'जम्मू', 'జమ్మూ', 'ಜಮ್ಮು', 'ജമ്മു', 'जम्मू', 'জম্মু', 'જમ્મુ', 'ਜੰਮੂ') },
    ],
  },
  {
    id: 'LA',
    type: 'ut',
    name: L('Ladakh', 'லடாக்', 'लद्दाख', 'లడఖ్', 'ಲಡಾಖ್', 'ലഡാക്ക്', 'लडाख', 'লাদাখ', 'લદ્દાખ', 'ਲੱਦਾਖ'),
    districts: [
      { id: 'la-leh', lat: 34.1526, lng: 77.5771, name: L('Leh', 'லே', 'लेह', 'లేహ్', 'ಲೇಹ್', 'ലേ', 'लेह', 'লেহ', 'લેહ', 'ਲੇਹ') },
      { id: 'la-kgl', lat: 34.5539, lng: 76.1349, name: L('Kargil', 'கார்கில்', 'कारगिल', 'కార్గిల్', 'ಕಾರ್ಗಿಲ್', 'കാർഗിൽ', 'कारगिल', 'কার্গিল', 'કારગિલ', 'ਕਾਰਗਿਲ') },
    ],
  },
  {
    id: 'LD',
    type: 'ut',
    name: L('Lakshadweep', 'லட்சத்தீவு', 'लक्षद्वीप', 'లక్షద్వీప్', 'ಲಕ್ಷದ್ವೀಪ', 'ലക്ഷദ്വീപ്', 'लक्षद्वीप', 'লাক্ষাদ্বীপ', 'લક્ષદ્વીપ', 'ਲਕਸ਼ਦੀਪ'),
    districts: [
      { id: 'ld-kvt', lat: 10.5667, lng: 72.6417, name: L('Kavaratti', 'கவரத்தி', 'कवरत्ती', 'కవరత్తి', 'ಕವರತ್ತಿ', 'കവരത്തി', 'कवरत्ती', 'কাভারাত্তি', 'કવરત્તી', 'ਕਵਰੱਤੀ') },
    ],
  },
  {
    id: 'PY',
    type: 'ut',
    name: L('Puducherry', 'புதுச்சேரி', 'पुदुचेरी', 'పుదుచ్చేరి', 'ಪುದುಚೇರಿ', 'പുതുച്ചേരി', 'पुद्दुचेरी', 'পুদুচেরি', 'પુડુચેરી', 'ਪੁਡੂਚੇਰੀ'),
    districts: [
      { id: 'py-pdy', lat: 11.9416, lng: 79.8083, name: L('Puducherry', 'புதுச்சேரி', 'पुदुचेरी', 'పుదుచ్చేరి', 'ಪುದುಚೇರಿ', 'പുതുച്ചേരി', 'पुद्दुचेरी', 'পুদুচেরি', 'પુડુચેરી', 'ਪੁਡੂਚੇਰੀ') },
      { id: 'py-kkl', lat: 10.9254, lng: 79.838, name: L('Karaikal', 'காரைக்கால்', 'कराइकल', 'కారైకాల్', 'ಕಾರೈಕಲ್', 'കാരയ്ക്കൽ', 'कराइकल', 'করাইকাল', 'કરાઈકલ', 'ਕਰਾਈਕਲ') },
    ],
  },
];

// Additional official districts for all 28 States and 8 Union Territories.
// Existing districts above keep their exact lat/lng and multilingual names untouched;
// newly added districts fall back to English names and the state's center coordinates.
const EXTRA_DISTRICTS = {
  AP: ['Alluri Sitharama Raju', 'Anakapalli', 'Ananthapuramu', 'Annamayya', 'Bapatla', 'Chittoor', 'Dr. B. R. Ambedkar Konaseema', 'East Godavari', 'Eluru', 'Kakinada', 'Krishna', 'Kurnool', 'Nandyal', 'Palnadu', 'Parvathipuram Manyam', 'Prakasam', 'Sri Potti Sriramulu Nellore', 'Sri Sathya Sai', 'Srikakulam', 'Vizianagaram', 'West Godavari', 'YSR Kadapa'],
  AR: ['Anjaw', 'Changlang', 'Dibang Valley', 'East Kameng', 'East Siang', 'Kamle', 'Kra Daadi', 'Kurung Kumey', 'Lepa Rada', 'Lohit', 'Longding', 'Lower Dibang Valley', 'Lower Siang', 'Lower Subansiri', 'Namsai', 'Pakke Kessang', 'Shi Yomi', 'Siang', 'Tirap', 'Upper Siang', 'Upper Subansiri', 'West Kameng', 'West Siang'],
  AS: ['Bajali', 'Baksa', 'Barpeta', 'Biswanath', 'Bongaigaon', 'Charaideo', 'Chirang', 'Darrang', 'Dhemaji', 'Dhubri', 'Dima Hasao', 'Goalpara', 'Golaghat', 'Hailakandi', 'Hojai', 'Jorhat', 'Kamrup', 'Karbi Anglong', 'Karimganj', 'Kokrajhar', 'Lakhimpur', 'Majuli', 'Morigaon', 'Nagaon', 'Nalbari', 'Sivasagar', 'Sonitpur', 'South Salmara-Mankachar', 'Tamulpur', 'Tinsukia', 'Udalguri', 'West Karbi Anglong'],
  BR: ['Araria', 'Arwal', 'Aurangabad', 'Banka', 'Begusarai', 'Bhojpur', 'Buxar', 'Darbhanga', 'East Champaran', 'Gopalganj', 'Jamui', 'Jehanabad', 'Kaimur', 'Katihar', 'Khagaria', 'Kishanganj', 'Lakhisarai', 'Madhepura', 'Madhubani', 'Munger', 'Nalanda', 'Nawada', 'Purnia', 'Rohtas', 'Saharsa', 'Samastipur', 'Saran', 'Sheikhpura', 'Sheohar', 'Sitamarhi', 'Siwan', 'Supaul', 'Vaishali', 'West Champaran'],
  CG: ['Balod', 'Baloda Bazar', 'Balrampur', 'Bastar', 'Bemetara', 'Bijapur', 'Bilaspur', 'Dantewada', 'Dhamtari', 'Durg', 'Gariaband', 'Gaurela-Pendra-Marwahi', 'Janjgir-Champa', 'Jashpur', 'Kabirdham', 'Kanker', 'Khairagarh-Chhuikhadan-Gandai', 'Kondagaon', 'Korba', 'Koriya', 'Mahasamund', 'Manendragarh-Chirmiri-Bharatpur', 'Mohla-Manpur-Ambagarh Chowki', 'Mungeli', 'Narayanpur', 'Raigarh', 'Rajnandgaon', 'Sakti', 'Sarangarh-Bilaigarh', 'Sukma', 'Surajpur', 'Surguja'],
  GA: ['North Goa', 'South Goa'],
  GJ: ['Amreli', 'Anand', 'Aravalli', 'Banaskantha', 'Bharuch', 'Bhavnagar', 'Botad', 'Chhota Udaipur', 'Dahod', 'Dang', 'Devbhumi Dwarka', 'Gandhinagar', 'Gir Somnath', 'Jamnagar', 'Junagadh', 'Kheda', 'Kutch', 'Mahisagar', 'Mehsana', 'Morbi', 'Narmada', 'Navsari', 'Panchmahal', 'Patan', 'Porbandar', 'Sabarkantha', 'Surendranagar', 'Tapi', 'Valsad'],
  HR: ['Ambala', 'Bhiwani', 'Charkhi Dadri', 'Faridabad', 'Fatehabad', 'Hisar', 'Jhajjar', 'Jind', 'Kaithal', 'Karnal', 'Kurukshetra', 'Mahendragarh', 'Nuh', 'Palwal', 'Panchkula', 'Panipat', 'Rewari', 'Rohtak', 'Sirsa', 'Sonipat', 'Yamunanagar'],
  HP: ['Bilaspur', 'Chamba', 'Hamirpur', 'Kangra', 'Kinnaur', 'Kullu', 'Lahaul and Spiti', 'Mandi', 'Sirmaur', 'Solan', 'Una'],
  JH: ['Bokaro', 'Chatra', 'Deoghar', 'Dhanbad', 'Dumka', 'East Singhbhum', 'Garhwa', 'Giridih', 'Godda', 'Gumla', 'Hazaribagh', 'Jamtara', 'Khunti', 'Koderma', 'Latehar', 'Lohardaga', 'Pakur', 'Palamu', 'Ramgarh', 'Sahibganj', 'Seraikela Kharsawan', 'Simdega', 'West Singhbhum'],
  KA: ['Bagalkot', 'Ballari', 'Belagavi', 'Bengaluru Rural', 'Bidar', 'Chamarajanagar', 'Chikkaballapur', 'Chikkamagaluru', 'Chitradurga', 'Dakshina Kannada', 'Davanagere', 'Dharwad', 'Gadag', 'Hassan', 'Haveri', 'Kalaburagi', 'Kodagu', 'Kolar', 'Koppal', 'Mandya', 'Raichur', 'Ramanagara', 'Shivamogga', 'Tumakuru', 'Udupi', 'Uttara Kannada', 'Vijayanagara', 'Vijayapura', 'Yadgir'],
  KL: ['Alappuzha', 'Ernakulam', 'Idukki', 'Kannur', 'Kasaragod', 'Kollam', 'Kottayam', 'Malappuram', 'Palakkad', 'Pathanamthitta', 'Thrissur', 'Wayanad'],
  MP: ['Agar Malwa', 'Alirajpur', 'Anuppur', 'Ashoknagar', 'Balaghat', 'Barwani', 'Betul', 'Bhind', 'Burhanpur', 'Chhatarpur', 'Chhindwara', 'Damoh', 'Datia', 'Dewas', 'Dhar', 'Dindori', 'Guna', 'Harda', 'Hoshangabad', 'Jhabua', 'Katni', 'Khandwa', 'Khargone', 'Maihar', 'Mandla', 'Mandsaur', 'Morena', 'Narsinghpur', 'Neemuch', 'Niwari', 'Panna', 'Raisen', 'Rajgarh', 'Ratlam', 'Rewa', 'Sagar', 'Satna', 'Sehore', 'Seoni', 'Shahdol', 'Shajapur', 'Sheopur', 'Shivpuri', 'Sidhi', 'Singrauli', 'Tikamgarh', 'Ujjain', 'Umaria', 'Vidisha'],
  MH: ['Ahmednagar', 'Akola', 'Amravati', 'Beed', 'Bhandara', 'Buldhana', 'Chandrapur', 'Dhule', 'Gadchiroli', 'Gondia', 'Hingoli', 'Jalgaon', 'Jalna', 'Kolhapur', 'Latur', 'Nanded', 'Nandurbar', 'Osmanabad', 'Palghar', 'Parbhani', 'Raigad', 'Ratnagiri', 'Sangli', 'Satara', 'Sindhudurg', 'Solapur', 'Thane', 'Wardha', 'Washim', 'Yavatmal'],
  MN: ['Bishnupur', 'Chandel', 'Churachandpur', 'Imphal East', 'Imphal West', 'Jiribam', 'Kakching', 'Kamjong', 'Kangpokpi', 'Noney', 'Pherzawl', 'Senapati', 'Tamenglong', 'Tengnoupal', 'Thoubal', 'Ukhrul'],
  ML: ['East Garo Hills', 'East Jaintia Hills', 'East Khasi Hills', 'Eastern West Khasi Hills', 'North Garo Hills', 'Ri Bhoi', 'South Garo Hills', 'South West Garo Hills', 'South West Khasi Hills', 'West Garo Hills', 'West Jaintia Hills', 'West Khasi Hills'],
  MZ: ['Aizawl', 'Champhai', 'Hnahthial', 'Khawzawl', 'Kolasib', 'Lawngtlai', 'Lunglei', 'Mamit', 'Saiha', 'Saitual', 'Serchhip'],
  NL: ['Chumoukedima', 'Dimapur', 'Kiphire', 'Kohima', 'Longleng', 'Mokokchung', 'Mon', 'Niuland', 'Noklak', 'Peren', 'Phek', 'Shamator', 'Tseminyu', 'Tuensang', 'Wokha', 'Zunheboto'],
  OD: ['Angul', 'Balangir', 'Balasore', 'Bargarh', 'Bhadrak', 'Boudh', 'Deogarh', 'Dhenkanal', 'Gajapati', 'Ganjam', 'Jagatsinghpur', 'Jajpur', 'Jharsuguda', 'Kalahandi', 'Kandhamal', 'Kendrapara', 'Kendujhar', 'Khordha', 'Koraput', 'Malkangiri', 'Mayurbhanj', 'Nabarangpur', 'Nayagarh', 'Nuapada', 'Puri', 'Rayagada', 'Sambalpur', 'Subarnapur', 'Sundargarh'],
  PB: ['Barnala', 'Bathinda', 'Faridkot', 'Fatehgarh Sahib', 'Fazilka', 'Ferozepur', 'Gurdaspur', 'Hoshiarpur', 'Kapurthala', 'Malerkotla', 'Mansa', 'Moga', 'Pathankot', 'Patiala', 'Rupnagar', 'SAS Nagar (Mohali)', 'SBS Nagar', 'Sangrur', 'Sri Muktsar Sahib', 'Tarn Taran'],
  RJ: ['Ajmer', 'Alwar', 'Anupgarh', 'Balotra', 'Banswara', 'Baran', 'Barmer', 'Beawar', 'Bharatpur', 'Bhilwara', 'Bikaner', 'Bundi', 'Chittorgarh', 'Churu', 'Dausa', 'Deeg', 'Dholpur', 'Didwana-Kuchaman', 'Dudu', 'Dungarpur', 'Gangapur City', 'Hanumangarh', 'Jaisalmer', 'Jalore', 'Jhalawar', 'Jhunjhunu', 'Karauli', 'Kekri', 'Khairthal-Tijara', 'Kota', 'Kotputli-Behror', 'Nagaur', 'Neem Ka Thana', 'Pali', 'Phalodi', 'Pratapgarh', 'Rajsamand', 'Salumbar', 'Sanchore', 'Sawai Madhopur', 'Shahpura', 'Sikar', 'Sirohi', 'Sri Ganganagar', 'Tonk'],
  SK: ['Gangtok', 'Gyalshing', 'Mangan', 'Namchi', 'Pakyong', 'Soreng'],
  TN: ['Ariyalur', 'Chengalpattu', 'Cuddalore', 'Dharmapuri', 'Dindigul', 'Erode', 'Kallakurichi', 'Kancheepuram', 'Kanniyakumari', 'Karur', 'Krishnagiri', 'Mayiladuthurai', 'Nagapattinam', 'Namakkal', 'Nilgiris', 'Perambalur', 'Pudukkottai', 'Ramanathapuram', 'Ranipet', 'Sivaganga', 'Tenkasi', 'Thanjavur', 'Theni', 'Thoothukudi', 'Tiruchirappalli', 'Tirunelveli', 'Tirupathur', 'Tiruppur', 'Tiruvallur', 'Tiruvannamalai', 'Tiruvarur', 'Vellore', 'Virudhunagar'],
  TS: ['Adilabad', 'Bhadradri Kothagudem', 'Hanamkonda', 'Jagtial', 'Jangaon', 'Jayashankar Bhupalpally', 'Jogulamba Gadwal', 'Kamareddy', 'Karimnagar', 'Khammam', 'Kumuram Bheem', 'Mahabubabad', 'Mahabubnagar', 'Mancherial', 'Medak', 'Medchal-Malkajgiri', 'Mulugu', 'Nagarkurnool', 'Nalgonda', 'Narayanpet', 'Nirmal', 'Nizamabad', 'Peddapalli', 'Rajanna Sircilla', 'Rangareddy', 'Sangareddy', 'Siddipet', 'Suryapet', 'Vikarabad', 'Wanaparthy', 'Yadadri Bhuvanagiri'],
  TR: ['Dhalai', 'Gomati', 'Khowai', 'North Tripura', 'Sepahijala', 'South Tripura', 'Unakoti', 'West Tripura'],
  UP: ['Aligarh', 'Ambedkar Nagar', 'Amethi', 'Amroha', 'Auraiya', 'Ayodhya', 'Azamgarh', 'Baghpat', 'Bahraich', 'Ballia', 'Balrampur', 'Banda', 'Barabanki', 'Bareilly', 'Basti', 'Bhadohi', 'Bijnor', 'Budaun', 'Bulandshahr', 'Chandauli', 'Chitrakoot', 'Deoria', 'Etah', 'Etawah', 'Farrukhabad', 'Fatehpur', 'Firozabad', 'Gautam Buddha Nagar', 'Ghaziabad', 'Ghazipur', 'Gonda', 'Gorakhpur', 'Hamirpur', 'Hapur', 'Hardoi', 'Hathras', 'Jalaun', 'Jaunpur', 'Jhansi', 'Kannauj', 'Kanpur Dehat', 'Kasganj', 'Kaushambi', 'Kushinagar', 'Lakhimpur Kheri', 'Lalitpur', 'Maharajganj', 'Mahoba', 'Mainpuri', 'Mathura', 'Mau', 'Meerut', 'Mirzapur', 'Moradabad', 'Muzaffarnagar', 'Pilibhit', 'Pratapgarh', 'Rae Bareli', 'Rampur', 'Saharanpur', 'Sambhal', 'Sant Kabir Nagar', 'Shahjahanpur', 'Shamli', 'Shravasti', 'Siddharthnagar', 'Sitapur', 'Sonbhadra', 'Sultanpur', 'Unnao'],
  UK: ['Almora', 'Bageshwar', 'Chamoli', 'Champawat', 'Haridwar', 'Nainital', 'Pauri Garhwal', 'Pithoragarh', 'Rudraprayag', 'Tehri Garhwal', 'Udham Singh Nagar', 'Uttarkashi'],
  WB: ['Alipurduar', 'Bankura', 'Birbhum', 'Cooch Behar', 'Dakshin Dinajpur', 'Hooghly', 'Howrah', 'Jalpaiguri', 'Jhargram', 'Kalimpong', 'Malda', 'Murshidabad', 'Nadia', 'North 24 Parganas', 'Paschim Bardhaman', 'Paschim Medinipur', 'Purba Bardhaman', 'Purba Medinipur', 'Purulia', 'South 24 Parganas', 'Uttar Dinajpur'],
  AN: ['Nicobar', 'North and Middle Andaman', 'South Andaman'],
  CH: ['Chandigarh'],
  DN: ['Dadra and Nagar Haveli', 'Daman', 'Diu'],
  DL: ['Central Delhi', 'East Delhi', 'New Delhi', 'North Delhi', 'North East Delhi', 'North West Delhi', 'Shahdara', 'South Delhi', 'South East Delhi', 'South West Delhi', 'West Delhi'],
  JK: ['Anantnag', 'Bandipora', 'Baramulla', 'Budgam', 'Doda', 'Ganderbal', 'Kathua', 'Kishtwar', 'Kulgam', 'Kupwara', 'Poonch', 'Pulwama', 'Rajouri', 'Ramban', 'Reasi', 'Samba', 'Shopian', 'Udhampur'],
  LA: ['Kargil', 'Leh'],
  LD: ['Lakshadweep'],
  PY: ['Mahe', 'Yanam'],
};

for (const state of locations) {
  const extras = EXTRA_DISTRICTS[state.id];
  if (!extras || !extras.length) continue;
  const fallbackLat = state.districts[0]?.lat ?? 20.5937;
  const fallbackLng = state.districts[0]?.lng ?? 78.9629;
  const existingNames = new Set(
    state.districts.map((d) => String(d.name?.en || '').toLowerCase())
  );
  for (const districtName of extras) {
    if (existingNames.has(districtName.toLowerCase())) continue;
    existingNames.add(districtName.toLowerCase());
    state.districts.push({
      id: `${state.id.toLowerCase()}-${districtName.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`,
      lat: fallbackLat,
      lng: fallbackLng,
      name: { en: districtName },
    });
  }
  state.districts.sort((a, b) =>
    String(a.name?.en || '').localeCompare(String(b.name?.en || ''))
  );
}

export default locations;
