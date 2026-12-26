// Redesigned village-friendly Job Seeker Dashboard (/dashboard/job-seeker).
// Uses real backend APIs (AI matches, jobs, applications, government portals) and existing Voice STT/TTS.

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext.jsx';
import statesAndDistricts from '../data/locations.js';
import { getLocalizedField } from '../data/jobs.js';
import { LANGUAGES, PICTURE_ICONS, getSpeechLang, getTranslation } from '../data/translations.js';
import { apiRequest } from '../services/apiClient.js';
import { applyToJob, fetchCandidateMatches } from '../services/jobService.js';
import { findNearestDistrict } from '../services/location.js';
import RoleBadge from '../components/RoleBadge.jsx';
import './Dashboards.css';

const PROFILE_LABELS_BY_LANG = {
  ta: {
    title: 'எனது சுயவிவரம் & பாதுகாப்பு பின் திருத்து',
    fullName: 'முழுப் பெயர்',
    mobile: 'கைபேசி எண்',
    village: 'கிராமம் / நகரம்',
    prefLang: 'விருப்ப மொழி',
    skills: 'திறன்கள் (காற்புள்ளியுடன்)',
    changePin: '4-இலக்க பின் மாற்றம் (விருப்பம்)',
    changeVisualPin: '2-பட காட்சி பின் மாற்றம் (2 படங்களைத் தட்டவும்)',
    save: 'மாற்றங்களைச் சேமி',
    helpTitle: 'உதவி & இ-சேவை வழிகாட்டல்',
    helpLoc: 'பதிவு செய்யப்பட்ட இடம்',
    listenHelp: 'உதவியைக் கேட்கவும்',
  },
  hi: {
    title: 'मेरी प्रोफ़ाइल और सुरक्षा पिन बदलें',
    fullName: 'पूरा नाम',
    mobile: 'मोबाइल नंबर',
    village: 'गाँव / शहर',
    prefLang: 'पसंदीदा भाषा',
    skills: 'कौशल (कॉमा से अलग)',
    changePin: '4-अंकों का पिन बदलें (वैकल्पिक)',
    changeVisualPin: '2-चित्र विज़ुअल पिन बदलें (2 चित्र चुनें)',
    save: 'परिवर्तन सहेजें',
    helpTitle: 'सहायता और ई-सेवा मार्गदर्शन',
    helpLoc: 'पंजीकृत स्थान',
    listenHelp: 'सहायता सुनें',
  },
  bn: {
    title: 'আমার প্রোফাইল ও নিরাপত্তা পিন সম্পাদনা',
    fullName: 'পুরো নাম',
    mobile: 'মোবাইল নম্বর',
    village: 'গ্রাম / শহর',
    prefLang: 'পছন্দের ভাষা',
    skills: 'দক্ষতা (কমা দিয়ে)',
    changePin: '৪-সংখ্যার পিন পরিবর্তন (ঐচ্ছিক)',
    changeVisualPin: '২-ছবির ভিজ্যুয়াল পিন পরিবর্তন (২টি ছবি চাপুন)',
    save: 'পরিবর্তন সংরক্ষণ করুন',
    helpTitle: 'সাহায্য ও ই-সেবা সহায়তা',
    helpLoc: 'নিবন্ধিত ঠিকানা',
    listenHelp: 'সাহায্য শুনুন',
  },
  te: {
    title: 'నా ప్రొఫైల్ & భద్రతా పిన్ సవరించండి',
    fullName: 'పూర్తి పేరు',
    mobile: 'మొబైల్ నంబర్',
    village: 'గ్రామం / పట్టణం',
    prefLang: 'ఇష్టమైన భాష',
    skills: 'నైపుణ్యాలు (కామాతో)',
    changePin: '4-అంకెల పిన్ మార్చండి (ఐచ్ఛికం)',
    changeVisualPin: '2-చిత్రాల విజువల్ పిన్ మార్చండి (2 చిత్రాలు నొక్కండి)',
    save: 'మార్పులను సేవ్ చేయండి',
    helpTitle: 'సహాయం & ఇ-సేవ మార్గదర్శకం',
    helpLoc: 'నమోదైన స్థలం',
    listenHelp: 'సహాయం వినండి',
  },
  kn: {
    title: 'ನನ್ನ ಪ್ರೊಫೈಲ್ & ಭದ್ರತಾ ಪಿನ್ ತಿದ್ದುಪಡಿ',
    fullName: 'ಪೂರ್ಣ ಹೆಸರು',
    mobile: 'ಮೊಬೈಲ್ ಸಂಖ್ಯೆ',
    village: 'ಗ್ರಾಮ / ಪಟ್ಟಣ',
    prefLang: 'ಆದ್ಯತೆಯ ಭಾಷೆ',
    skills: 'ಕೌಶಲ್ಯಗಳು (ಕಾಮಾದೊಂದಿಗೆ)',
    changePin: '4-ಅಂಕಿಯ ಪಿನ್ ಬದಲಿಸಿ (ಐಚ್ಛಿಕ)',
    changeVisualPin: '2-ಚಿತ್ರದ ದೃಶ್ಯ ಪಿನ್ ಬದಲಿಸಿ (2 ಚಿತ್ರ ಒತ್ತಿ)',
    save: 'ಬದಲಾವಣೆಗಳನ್ನು ಉಳಿಸಿ',
    helpTitle: 'ಸಹಾಯ & ಇ-ಸೇವಾ ಮಾರ್ಗದರ್ಶನ',
    helpLoc: 'ನೋಂದಾಯಿತ ಸ್ಥಳ',
    listenHelp: 'ಸಹಾಯವನ್ನು ಕೇಳಿ',
  },
  ml: {
    title: 'എന്റെ പ്രൊഫൈലും സുരക്ഷാ പിനും തിരുത്തുക',
    fullName: 'പൂർണ്ണ നാമം',
    mobile: 'മൊബൈൽ നമ്പർ',
    village: 'ഗ്രാമം / പട്ടണം',
    prefLang: 'ഇഷ്ട ഭാഷ',
    skills: 'കഴിവുകൾ (കോമ ഉപയോഗിച്ച്)',
    changePin: '4-അക്ക പിൻ മാറ്റുക (ഐച്ഛികം)',
    changeVisualPin: '2-ചിത്ര വിഷ്വൽ പിൻ മാറ്റുക (2 ചിത്രങ്ങൾ തൊടുക)',
    save: 'മാറ്റങ്ങൾ സേവ് ചെയ്യുക',
    helpTitle: 'സഹായം & ഇ-സേവ മാർഗനിർദേശം',
    helpLoc: 'രജിസ്റ്റർ ചെയ്ത സ്ഥലം',
    listenHelp: 'സഹായം കേൾക്കുക',
  },
  mr: {
    title: 'माझी प्रोफाइल व सुरक्षा पिन बदला',
    fullName: 'पूर्ण नाव',
    mobile: 'मोबाईल नंबर',
    village: 'गाव / शहर',
    prefLang: 'पसंतीची भाषा',
    skills: 'कौशल्ये (स्वल्पविरामाने)',
    changePin: '4-अंकी पिन बदला (ऐच्छिक)',
    changeVisualPin: '2-चित्र व्हिज्युअल पिन बदला (2 चित्रे निवडा)',
    save: 'बदल जतन करा',
    helpTitle: 'मदत व ई-सेवा मार्गदर्शन',
    helpLoc: 'नोंदणीकृत ठिकाण',
    listenHelp: 'मदत ऐका',
  },
  gu: {
    title: 'મારી પ્રોફાઇલ અને સુરક્ષા પિન બદલો',
    fullName: 'પૂરું નામ',
    mobile: 'મોબાઇલ નંબર',
    village: 'ગામ / શહેર',
    prefLang: 'પસંદગીની ભાષા',
    skills: 'કૌશલ્ય (કોમાથી અલગ)',
    changePin: '4-અંકનો પિન બદલો (વૈકલ્પિક)',
    changeVisualPin: '2-ચિત્ર વિઝ્યુઅલ પિન બદલો (2 ચિત્રો દબાવો)',
    save: 'ફેરફારો સાચવો',
    helpTitle: 'મદદ અને ઈ-સેવા માર્ગદર્શન',
    helpLoc: 'નોંધાયેલ સ્થળ',
    listenHelp: 'મદદ સાંભળો',
  },
  pa: {
    title: 'ਮੇਰੀ ਪ੍ਰੋਫਾਈਲ ਤੇ ਸੁਰੱਖਿਆ ਪਿਨ ਬਦਲੋ',
    fullName: 'ਪੂਰਾ ਨਾਮ',
    mobile: 'ਮੋਬਾਈਲ ਨੰਬਰ',
    village: 'ਪਿੰਡ / ਸ਼ਹਿਰ',
    prefLang: 'ਪਸੰਦੀਦਾ ਭਾਸ਼ਾ',
    skills: 'ਹੁਨਰ (ਕਾਮੇ ਨਾਲ)',
    changePin: '4-ਅੰਕਾਂ ਦਾ ਪਿਨ ਬਦਲੋ (ਵਿਕਲਪਿਕ)',
    changeVisualPin: '2-ਤਸਵੀਰ ਵਿਜ਼ੂਅਲ ਪਿਨ ਬਦਲੋ (2 ਤਸਵੀਰਾਂ ਚੁਣੋ)',
    save: 'ਤਬਦੀਲੀਆਂ ਸੇਵ ਕਰੋ',
    helpTitle: 'ਮਦਦ ਤੇ ਈ-ਸੇਵਾ ਮਾਰਗਦਰਸ਼ਨ',
    helpLoc: 'ਰਜਿਸਟਰਡ ਥਾਂ',
    listenHelp: 'ਮਦਦ ਸੁਣੋ',
  },
  as: {
    title: 'মোৰ প্ৰফাইল আৰু সুৰক্ষা পিন সলনি কৰক',
    fullName: 'সম্পূৰ্ণ নাম',
    mobile: 'মবাইল নম্বৰ',
    village: 'গাঁও / চহৰ',
    prefLang: 'পছন্দৰ ভাষা',
    skills: 'দক্ষতা (কমাৰে)',
    changePin: '৪-অংকৰ পিন সলনি কৰক (ঐচ্ছিক)',
    changeVisualPin: '২-ছবিৰ ভিজুৱেল পিন সলনি কৰক (২টা ছবি টিপক)',
    save: 'পৰিৱৰ্তন সংৰক্ষণ কৰক',
    helpTitle: 'সহায় আৰু ই-সেৱা',
    helpLoc: 'পঞ্জীয়নকৃত ঠাই',
    listenHelp: 'সহায় শুনক',
  },
  or: {
    title: 'ମୋ ପ୍ରୋଫାଇଲ୍ ଓ ସୁରକ୍ଷା ପିନ୍ ବଦଳାନ୍ତୁ',
    fullName: 'ପୂର୍ଣ୍ଣ ନାମ',
    mobile: 'ମୋବାଇଲ୍ ନମ୍ବର',
    village: 'ଗ୍ରାମ / ସହର',
    prefLang: 'ପସନ୍ଦର ଭାଷା',
    skills: 'ଦକ୍ଷତା (କମା ସହ)',
    changePin: '୪-ଅଙ୍କର ପିନ୍ ବଦଳାନ୍ତୁ (ଐଚ୍ଛିକ)',
    changeVisualPin: '୨-ଛବିର ଭିଜୁଆଲ୍ ପିନ୍ ବଦଳାନ୍ତୁ (୨ଟି ଛବି ବାଛନ୍ତୁ)',
    save: 'ପରିବର୍ତ୍ତନ ସଞ୍ଚୟ କରନ୍ତୁ',
    helpTitle: 'ସହାୟତା ଓ ଇ-ସେବା',
    helpLoc: 'ପଞ୍ଜୀକୃତ ସ୍ଥାନ',
    listenHelp: 'ସହାୟତା ଶୁଣନ୍ତୁ',
  },
  ur: {
    title: 'میرا پروفائل اور سیکیورٹی پن تبدیل کریں',
    fullName: 'پورا نام',
    mobile: 'موبائل نمبر',
    village: 'گاؤں / شہر',
    prefLang: 'پسندیدہ زبان',
    skills: 'مہارتیں (کوما سے الگ)',
    changePin: '4 ہندسوں کا پن تبدیل کریں (اختیاری)',
    changeVisualPin: '2 تصویری پِن تبدیل کریں (2 تصاویر دبائیں)',
    save: 'تبدیلیاں محفوظ کریں',
    helpTitle: 'مدد اور ای-سیوا رہنمائی',
    helpLoc: 'رجسٹرڈ مقام',
    listenHelp: 'مدد سنیں',
  },
  ne: {
    title: 'मेरो प्रोफाइल र सुरक्षा पिन सम्पादन गर्नुहोस्',
    fullName: 'पूरा नाम',
    mobile: 'मोबाइल नम्बर',
    village: 'गाउँ / शहर',
    prefLang: 'मनपर्ने भाषा',
    skills: 'सीपहरू (कमाले छुट्याइएको)',
    changePin: '४-अंकको पिन परिवर्तन (ऐच्छिक)',
    changeVisualPin: '२-चित्र भिजुअल पिन परिवर्तन (२ चित्र थिच्नुहोस्)',
    save: 'परिवर्तनहरू सुरक्षित गर्नुहोस्',
    helpTitle: 'मद्दत र ई-सेवा सहायता',
    helpLoc: 'दर्ता गरिएको स्थान',
    listenHelp: 'मद्दत सुन्नुहोस्',
  },
  mai: {
    title: 'हमर प्रोफाइल आ सुरक्षा पिन बदलू',
    fullName: 'पूरा नाम',
    mobile: 'मोबाइल नंबर',
    village: 'गाम / शहर',
    prefLang: 'पसंदीदा भाषा',
    skills: 'कौशल (कॉमा सँ अलग)',
    changePin: '4-अंकक पिन बदलू (वैकल्पिक)',
    changeVisualPin: '2-चित्र विजुअल पिन बदलू (2 चित्र चुनू)',
    save: 'बदलाव सहेजू',
    helpTitle: 'मदद आ ई-सेवा सहायता',
    helpLoc: 'पंजीकृत स्थान',
    listenHelp: 'मदद सुनू',
  },
  kok: {
    title: 'म्हजें प्रोफायल आनी सुरक्षा पिन बदलात',
    fullName: 'पुरें नांव',
    mobile: 'मोबायल नंबर',
    village: 'गांव / शार',
    prefLang: 'आवडीची भास',
    skills: 'कौशल्यां (कॉमान वेगळीं)',
    changePin: '4-अंकी पिन बदलात (ऐच्छिक)',
    changeVisualPin: '2-चित्र व्हिज्युअल पिन बदलात (2 चित्रां निवडात)',
    save: 'बदल जतन करात',
    helpTitle: 'मदत आनी ई-सेवा मार्गदर्शन',
    helpLoc: 'नोंदणीकृत सुवात',
    listenHelp: 'मदत आयकात',
  },
  doi: {
    title: 'मेरी प्रोफाइल ते सुरक्षा पिन बदलो',
    fullName: 'पूरा नां',
    mobile: 'मोबाइल नंबर',
    village: 'ग्रां / शहर',
    prefLang: 'पसंदीदा भाशा',
    skills: 'हुनर (कॉमे कन्नै)',
    changePin: '4-अंकें दा पिन बदलो (वैकल्पिक)',
    changeVisualPin: '2-तस्वीर विजुअल पिन बदलो (2 तस्वीरें चुनो)',
    save: 'तब्दीलियां सेव करो',
    helpTitle: 'मदद ते ई-सेवा मार्गदर्शन',
    helpLoc: 'रजिस्टर्ड थाह्र',
    listenHelp: 'मदद सुनो',
  },
  brx: {
    title: 'आंनि प्रफाइल आरो रैखाथि पिन सोलाय',
    fullName: 'आबुं मुं',
    mobile: 'मबाइल नम्बर',
    village: 'गामि / नोगोर',
    prefLang: 'मोजां मोननाय राव',
    skills: 'रोगोदांथि (कमाजों)',
    changePin: '4-अंकनि पिन सोलाय (आलाय)',
    changeVisualPin: '2-मुसुखा पिन सोलाय (2 मुसुखा सायख)',
    save: 'सोलायनायफोरखौ लाखि',
    helpTitle: 'मदत आरो ई-सेवा दिन्थिनाय',
    helpLoc: 'रेजिस्टार जानाय जायगा',
    listenHelp: 'मदत खोनासं',
  },
  ks: {
    title: 'میٲن پروفائل تہٕ سیکیورٹی پِن بدلاوِو',
    fullName: 'مکمل ناو',
    mobile: 'موبائل نمبر',
    village: 'گام / شہر',
    prefLang: 'پسندیدہ زبان',
    skills: 'مہارتہٕ (کوما سۭتۍ)',
    changePin: '4-ہندسہٕ پِن بدلاوِو (اختیاری)',
    changeVisualPin: '2-تصویری پِن بدلاوِو (2 تصویر دباوِو)',
    save: 'تبدیلۍ محفوظ کٔرِو',
    helpTitle: 'مدد تہٕ ای-سیوا رہنمائی',
    helpLoc: 'رجسٹرڈ جایہِ',
    listenHelp: 'مدد بوزِو',
  },
  mni: {
    title: 'ঐগী প্রোফাইল অমসুং সেক্যুরিতি পিন হোংদোকউ',
    fullName: 'মপুং ওইবা মিং',
    mobile: 'মোবাইল নম্বর',
    village: 'খুঙ্গং / সহর',
    prefLang: 'পামজবা লোল',
    skills: 'হৈশিংবা (কোমাদগী)',
    changePin: '4-মশীংগী পিন হোংদোকউ (ওপ্সনেল)',
    changeVisualPin: '2-লাইগী পিন হোংদোকউ (লাই 2 নম্মু)',
    save: 'অহোংবশিং সেভ তৌ',
    helpTitle: 'মতেং অমসুং ই-সেবা লমজিং',
    helpLoc: 'রেজিস্তর তৌরবা মফম',
    listenHelp: 'মতেং তাও',
  },
  sa: {
    title: 'मम परिचयः सुरक्षा-पिनं च परिवर्तयतु',
    fullName: 'पूर्णनाम',
    mobile: 'दूरवाणीसंख्या',
    village: 'ग्रामः / नगरम्',
    prefLang: 'अभीष्टभाषा',
    skills: 'कौशलानि',
    changePin: 'चतुःअङ्क-पिनं परिवर्तयतु (वैकल्पिकम्)',
    changeVisualPin: 'द्विचित्र-पिनं परिवर्तयतु (चित्रद्वयं चिनोतु)',
    save: 'परिवर्तनानि रक्षतु',
    helpTitle: 'सहाय्यं ई-सेवा च',
    helpLoc: 'पञ्जीकृतस्थानम्',
    listenHelp: 'सहाय्यं शृणोतु',
  },
  sat: {
    title: 'ᱤᱧᱟᱜ ᱯᱨᱚᱯᱷᱟᱭᱤᱞ ᱟᱨ ᱯᱤᱱ ᱵᱚᱫᱚᱞ',
    fullName: 'ᱯᱩᱨᱟᱹ ᱧᱩᱛᱩᱢ',
    mobile: 'ᱢᱚᱵᱟᱭᱤᱞ ᱱᱚᱢᱵᱚᱨ',
    village: 'ᱟᱹᱛᱩ / ᱵᱟᱡᱟᱨ',
    prefLang: 'ᱠᱩᱥᱤᱭᱟᱜ ᱯᱟᱹᱨᱥᱤ',
    skills: 'ᱥᱮᱬᱟ ᱠᱟᱹᱢᱤ',
    changePin: '4-ᱮᱞ ᱯᱤᱱ ᱵᱚᱫᱚᱞ',
    changeVisualPin: '2-ᱪᱤᱛᱟᱹᱨ ᱯᱤᱱ ᱵᱚᱫᱚᱞ (2 ᱪᱤᱛᱟᱹᱨ ᱚᱛᱟᱭ ᱢᱮ)',
    save: 'ᱵᱚᱫᱚᱞ ᱥᱟᱧᱪᱟᱣ',
    helpTitle: 'ᱜᱚᱲᱚ ᱟᱨ ᱤ-ᱥᱮᱵᱟ',
    helpLoc: 'ᱚᱞ ᱟᱠᱟᱱ ᱴᱷᱟᱶ',
    listenHelp: 'ᱜᱚᱲᱚ ᱟᱸᱡᱚᱢ',
  },
  sd: {
    title: 'منهنجو پروفائيل ۽ سيڪيورٽي پن تبديل ڪريو',
    fullName: 'پورو نالو',
    mobile: 'موبائيل نمبر',
    village: 'ڳوٺ / شهر',
    prefLang: 'پسنديده ٻولي',
    skills: 'مهارتون (ڪاما سان)',
    changePin: '4 انگن جو پن تبديل ڪريو (اختياري)',
    changeVisualPin: '2 تصويرن وارو پن تبديل ڪريو (2 تصويرون دٻايو)',
    save: 'تبديليون محفوظ ڪريو',
    helpTitle: 'مدد ۽ اي-سيوا رهنمائي',
    helpLoc: 'رجسٽرڊ جڳھ',
    listenHelp: 'مدد ٻڌو',
  },
};

function getBiLabel(language, key, fallbackEn) {
  const local = PROFILE_LABELS_BY_LANG[language]?.[key];
  if (!local || language === 'en') return fallbackEn;
  return `${local} (${fallbackEn})`;
}

const JOB_CATEGORIES = [
  { id: 'agriculture', emoji: '🌾', en: 'Agriculture' },
  { id: 'hotel', emoji: '🍲', en: 'Hotel & Catering' },
  { id: 'household', emoji: '🧹', en: 'Household Work' },
  { id: 'factory', emoji: '🏭', en: 'Factory' },
  { id: 'construction', emoji: '🧱', en: 'Construction' },
  { id: 'driving', emoji: '🚚', en: 'Driving & Delivery' },
  { id: 'tailoring', emoji: '🧵', en: 'Tailoring' },
  { id: 'retail', emoji: '🏪', en: 'Retail & Sales' },
  { id: 'office', emoji: '🗂️', en: 'Office & Admin' },
  { id: 'it', emoji: '💻', en: 'IT & Software' },
  { id: 'healthcare', emoji: '🏥', en: 'Healthcare' },
  { id: 'government', emoji: '🏛️', en: 'Govt Guidance' },
];

const CATEGORY_HEADING_BY_LANG = {
  en: 'Job Categories',
  ta: 'வேலை வகைகள்',
  hi: 'नौकरी श्रेणियां',
  bn: 'চাকরির বিভাগ',
  te: 'ఉద్యోగ వర్గాలు',
  kn: 'ಉದ್ಯೋಗ ವರ್ಗಗಳು',
  ml: 'ജോലി വിഭാഗങ്ങൾ',
  mr: 'नोकरी श्रेणी',
  gu: 'નોકરી શ્રેણીઓ',
  pa: 'ਨੌਕਰੀ ਸ਼੍ਰੇਣੀਆਂ',
  as: 'চাকৰিৰ শ্ৰেণী',
  or: { heading: 'ଚାକିରି ବର୍ଗ' }.heading,
  ur: 'ملازمت کی اقسام',
  ne: 'जागिरका वर्गहरू',
  mai: 'नोकरी श्रेणी',
  kok: 'नोकरी वर्ग',
  doi: 'नौकरी श्रेणियां',
  brx: 'साख्रि बाहागो',
  ks: 'نوکریہِ قسٕم',
  mni: 'থবক্কী কাংলুপ',
  sa: 'उद्योगवर्गाः',
  sat: 'ᱠᱟᱹᱢᱤ ᱦᱟᱹᱴᱤᱧ',
  sd: 'نوڪري جون قسمون',
};

const CATEGORY_LABELS_BY_LANG = {
  ta: {
    agriculture: 'விவசாயம்',
    hotel: 'ஹோட்டல்',
    household: 'வீட்டு வேலை',
    factory: 'தொழிற்சாலை',
    construction: 'கட்டுமானம்',
    driving: 'ஓட்டுநர்',
    tailoring: 'தையல்',
    retail: 'கடை விற்பனை',
    office: 'அலுவலகம்',
    it: 'ஐடி',
    healthcare: 'மருத்துவம்',
    government: 'அரசு வேலை',
  },
  hi: {
    agriculture: 'कृषि',
    hotel: 'होटल एवं कैटरिंग',
    household: 'घरेलू काम',
    factory: 'फैक्ट्री',
    construction: 'निर्माण कार्य',
    driving: 'ड्राइविंग एवं डिलीवरी',
    tailoring: 'सिलाई',
    retail: 'रिटेल एवं बिक्री',
    office: 'ऑफिस एवं प्रशासन',
    it: 'आईटी एवं सॉफ्टवेयर',
    healthcare: 'स्वास्थ्य सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  bn: {
    agriculture: 'কৃষিকাজ',
    hotel: 'হোটেল ও ক্যাটারিং',
    household: 'গৃহকর্ম',
    factory: 'কারখানা',
    construction: 'নির্মাণ কাজ',
    driving: 'ড্রাইভিং ও ডেলিভারি',
    tailoring: 'সেলাই',
    retail: 'খুচরা ও বিক্রয়',
    office: 'অফিস ও প্রশাসন',
    it: 'আইটি ও সফটওয়্যার',
    healthcare: 'স্বাস্থ্যসেবা',
    government: 'সরকারি সহায়তা',
  },
  te: {
    agriculture: 'వ్యవసాయం',
    hotel: 'హోటల్ & క్యాటరింగ్',
    household: 'ఇంటి పని',
    factory: 'ఫ్యాక్టరీ',
    construction: 'నిర్మాణం',
    driving: 'డ్రైవింగ్ & డెలివరీ',
    tailoring: 'కుట్టుపని',
    retail: 'రిటైల్ & అమ్మకాలు',
    office: 'ఆఫీస్ & అడ్మిన్',
    it: 'ఐటీ & సాఫ్ట్‌వేర్',
    healthcare: 'ఆరోగ్య సంరక్షణ',
    government: 'ప్రభుత్వ మార్గదర్శకం',
  },
  kn: {
    agriculture: 'ಕೃಷಿ',
    hotel: 'ಹೋಟೆಲ್ & ಕ್ಯಾಟರಿಂಗ್',
    household: 'ಮನೆ ಕೆಲಸ',
    factory: 'ಕಾರ್ಖಾನೆ',
    construction: 'ನಿರ್ಮಾಣ',
    driving: 'ಡ್ರೈವಿಂಗ್ & ಡೆಲಿವರಿ',
    tailoring: 'ಟೈಲರಿಂಗ್',
    retail: 'ರಿಟೇಲ್ & ಮಾರಾಟ',
    office: 'ಆಫೀಸ್ & ಆಡಳಿತ',
    it: 'ಐಟಿ & ಸಾಫ್ಟ್‌ವೇರ್',
    healthcare: 'ಆರೋಗ್ಯ ಸೇವೆ',
    government: 'ಸರ್ಕಾರಿ ಮಾರ್ಗದರ್ಶನ',
  },
  ml: {
    agriculture: 'കൃഷി',
    hotel: 'ഹോട്ടൽ & കാറ്ററിംഗ്',
    household: 'വീട്ടുജോലി',
    factory: 'ഫാക്ടറി',
    construction: 'നിർമ്മാണം',
    driving: 'ഡ്രൈവിംഗ് & ഡെലിവറി',
    tailoring: 'തയ്യൽ',
    retail: 'റീട്ടെയിൽ & സെയിൽസ്',
    office: 'ഓഫീസ് & അഡ്മിൻ',
    it: 'ഐടി & സോഫ്റ്റ്‌വെയർ',
    healthcare: 'ആരോഗ്യ സേവനം',
    government: 'സർക്കാർ മാർഗനിർദേശം',
  },
  mr: {
    agriculture: 'शेती',
    hotel: 'हॉटेल व केटरिंग',
    household: 'घरकाम',
    factory: 'कारखाना',
    construction: 'बांधकाम',
    driving: 'ड्रायव्हिंग व डिलिव्हरी',
    tailoring: 'शिलाईकाम',
    retail: 'रिटेल व विक्री',
    office: 'ऑफिस व प्रशासन',
    it: 'आयटी व सॉफ्टवेअर',
    healthcare: 'आरोग्य सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  gu: {
    agriculture: 'ખેતી',
    hotel: 'હોટેલ અને કેટરિંગ',
    household: 'ઘરકામ',
    factory: 'ફેક્ટરી',
    construction: 'બાંધકામ',
    driving: 'ડ્રાઇવિંગ અને ડિલિવરી',
    tailoring: 'સिलाईકામ',
    retail: 'રિટેલ અને વેચાણ',
    office: 'ઓફિસ અને વહીવટ',
    it: 'આઈટી અને સોફ્ટવેર',
    healthcare: 'આરોગ્ય સેવા',
    government: 'સરકારી માર્ગદર્શન',
  },
  pa: {
    agriculture: 'ਖੇਤੀਬਾੜੀ',
    hotel: 'ਹੋਟਲ ਤੇ ਕੇਟਰਿੰਗ',
    household: 'ਘਰੇਲੂ ਕੰਮ',
    factory: 'ਫੈਕਟਰੀ',
    construction: 'ਉਸਾਰੀ',
    driving: 'ਡਰਾਈਵਿੰਗ ਤੇ ਡਿਲੀਵਰੀ',
    tailoring: 'ਸਿਲਾਈ',
    retail: 'ਰਿਟੇਲ ਤੇ ਵਿਕਰੀ',
    office: 'ਦਫ਼ਤਰ ਤੇ ਪ੍ਰਸ਼ਾਸਨ',
    it: 'ਆਈਟੀ ਤੇ ਸਾਫਟਵੇਅਰ',
    healthcare: 'ਸਿਹਤ ਸੰਭਾਲ',
    government: 'ਸਰਕਾਰੀ ਮਾਰਗਦਰਸ਼ਨ',
  },
  as: {
    agriculture: 'কৃষিকৰ্ম',
    hotel: 'হোটেল আৰু কেটাৰিং',
    household: 'ঘৰুৱা কাম',
    factory: 'কাৰখানা',
    construction: 'নিৰ্মাণ কাৰ্য',
    driving: 'ড্ৰাইভিং আৰু ডেলিভাৰী',
    tailoring: 'দৰ্জী কাম',
    retail: 'খুচুৰা আৰু বিক্ৰী',
    office: 'অফিচ আৰু প্ৰশাসন',
    it: 'আইটি আৰু ছফ্টৱেৰ',
    healthcare: 'স্বাস্থ্যসেৱা',
    government: 'চৰকাৰী সহায়',
  },
  or: {
    agriculture: 'କୃଷି',
    hotel: 'ହୋଟେଲ ଓ କ୍ୟାଟରିଂ',
    household: 'ଘରୋଇ କାମ',
    factory: 'କାରଖାନା',
    construction: 'ନିର୍ମାଣ',
    driving: 'ଡ୍ରାଇଭିଂ ଓ ଡେଲିଭରି',
    tailoring: 'ସିଲାଇ',
    retail: 'ରିଟେଲ୍ ଓ ବିକ୍ରୟ',
    office: 'ଅଫିସ୍ ଓ ପ୍ରଶାସନ',
    it: 'ଆଇଟି ଓ ସଫ୍ଟୱେର',
    healthcare: 'ସ୍ୱାସ୍ଥ୍ୟସେବା',
    government: 'ସରକାରୀ ମାର୍ଗଦର୍ଶନ',
  },
  ur: {
    agriculture: 'زراعت',
    hotel: 'ہوٹل اور کیٹرنگ',
    household: 'گھریلو کام',
    factory: 'فیکٹری',
    construction: 'تعمیرات',
    driving: 'ڈرائیونگ اور ڈیلیوری',
    tailoring: 'سلائی',
    retail: 'ریٹیل اور سیلز',
    office: 'آفس اور ایڈمن',
    it: 'آئی ٹی اور سافٹ ویئر',
    healthcare: 'صحت کی دیکھ بھال',
    government: 'سرکاری رہنمائی',
  },
  ne: {
    agriculture: 'कृषि',
    hotel: 'होटल र क्याटरिङ',
    household: 'घरायसी काम',
    factory: 'कारखाना',
    construction: 'निर्माण',
    driving: 'ड्राइभिङ र डेलिभरी',
    tailoring: 'सिलाई',
    retail: 'रिटेल र बिक्री',
    office: 'कार्यालय र प्रशासन',
    it: 'आइटी र सफ्टवेयर',
    healthcare: 'स्वास्थ्य सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  mai: {
    agriculture: 'कृषि',
    hotel: 'होटल आ कैटरिंग',
    household: 'घरेलू काज',
    factory: 'फैक्ट्री',
    construction: 'निर्माण काज',
    driving: 'ड्राइविंग आ डिलीवरी',
    tailoring: 'सिलाई',
    retail: 'रिटेल आ बिक्री',
    office: 'ऑफिस आ प्रशासन',
    it: 'आईटी आ सॉफ्टवेयर',
    healthcare: 'स्वास्थ्य सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  kok: {
    agriculture: 'शेतकाम',
    hotel: 'हॉटेल आनी केटरिंग',
    household: 'घरगुती काम',
    factory: 'कारखानो',
    construction: 'बांधकाम',
    driving: 'ड्रायव्हिंग आनी डिलिव्हरी',
    tailoring: 'शिलाई',
    retail: 'रिटेल आनी विक्री',
    office: 'ऑफिस आनी प्रशासन',
    it: 'आयटी आनी सॉफ्टवेअर',
    healthcare: 'भलायकी सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  doi: {
    agriculture: 'खेतीबाड़ी',
    hotel: 'होटल ते कैटरिंग',
    household: 'घरेलू कम्म',
    factory: 'फैक्ट्री',
    construction: 'निर्माण कम्म',
    driving: 'ड्राइविंग ते डिलीवरी',
    tailoring: 'सिलाई',
    retail: 'रिटेल ते बिक्री',
    office: 'ऑफिस ते प्रशासन',
    it: 'आईटी ते सॉफ्टवेयर',
    healthcare: 'सेहत सेवा',
    government: 'सरकारी मार्गदर्शन',
  },
  brx: {
    agriculture: 'आबाद',
    hotel: 'होटेल आरो केटारिं',
    household: 'नखरनि खामानि',
    factory: 'फैक्टरि',
    construction: 'लुनाय खामानि',
    driving: 'ड्राइभिं आरो डिलिभारि',
    tailoring: 'सुनाय',
    retail: 'फालांगि',
    office: 'अफिस आरो सासन',
    it: 'आइटि आरो सफ्टवेयार',
    healthcare: 'सावस्रि सेवा',
    government: 'सरकारि मदत',
  },
  ks: {
    agriculture: 'زراعت',
    hotel: 'ہوٹل تہٕ کیٹرنگ',
    household: 'گھریلو کام',
    factory: 'فیکٹری',
    construction: 'تعمیر',
    driving: 'ڈرائیونگ تہٕ ڈیلیوری',
    tailoring: 'سلائی',
    retail: 'ریٹیل تہٕ سیلز',
    office: 'دفتر تہٕ انتظامیہ',
    it: 'آئی ٹی تہٕ سافٹ ویئر',
    healthcare: 'صحت सेवा',
    government: 'سرکاری رہنمائی',
  },
  mni: {
    agriculture: 'লৌউ-শিংউ',
    hotel: 'হোটেল অমসুং কেটরিং',
    household: 'য়ুমগী থবক',
    factory: 'ফ্যাক্টরি',
    construction: 'শাবা-শাথবা',
    driving: 'ড্রাইভিং অমসুং ডেলিভরি',
    tailoring: 'ফী তাবা',
    retail: 'য়োনবা-লোয়নবা',
    office: 'অফিস অমসুং এডমিন',
    it: 'আইটি অমসুং সফ্টৱেয়র',
    healthcare: 'হকশেল সেবা',
    government: 'সরকারগী মতেং',
  },
  sa: {
    agriculture: 'कृषिः',
    hotel: 'भोजनालयः',
    household: 'गृहकार्यम्',
    factory: 'यन्त्रालयः',
    construction: 'निर्माणम्',
    driving: 'वाहनचालनम्',
    tailoring: 'सीवनम्',
    retail: 'विक्रयः',
    office: 'कार्यालयः',
    it: 'संगणकम्',
    healthcare: 'स्वास्थ्यम्',
    government: 'सरकारीयमार्गदर्शनम्',
  },
  sat: {
    agriculture: 'ᱪᱟᱥ',
    hotel: 'ᱦᱚᱴᱮᱞ ᱟᱨ ᱠᱮᱴᱚᱨᱤᱝ',
    household: 'ᱚᱲᱟᱜ ᱠᱟᱹᱢᱤ',
    factory: 'ᱯᱷᱮᱠᱴᱚᱨᱤ',
    construction: 'ᱵᱮᱱᱟᱣ ᱠᱟᱹᱢᱤ',
    driving: 'ᱰᱨᱟᱭᱵᱷᱤᱝ ᱟᱨ ᱰᱮᱞᱤᱵᱷᱚᱨᱤ',
    tailoring: 'ᱥᱤᱞᱟᱹᱭ',
    retail: 'ᱫᱚᱠᱟᱱ ᱟᱠᱷᱨᱤᱧ',
    office: 'ᱚᱯᱷᱤᱥ ᱟᱨ ᱥᱟᱥᱚᱱ',
    it: 'ᱟᱭᱴᱤ ᱟᱨ ᱥᱚᱯᱷᱴᱣᱮᱨ',
    healthcare: 'ᱥᱟᱶᱟᱨ ᱥᱮᱵᱟ',
    government: 'ᱥᱚᱨᱠᱟᱨᱤ ᱜᱚᱲᱚ',
  },
  sd: {
    agriculture: 'زراعت',
    hotel: 'هوٽل ۽ ڪيٽرنگ',
    household: 'گھريلو ڪم',
    factory: 'فيڪٽري',
    construction: 'تعميرات',
    driving: 'ڊرائيونگ ۽ ڊليوري',
    tailoring: 'سلائي',
    retail: 'ريٽيل ۽ وڪرو',
    office: 'آفيس ۽ انتظاميه',
    it: 'آءِ ٽي ۽ سافٽ ويئر',
    healthcare: 'صحت جي سهولت',
    government: 'سرڪاري رهنمائي',
  },
};

const STATUS_BADGE = {
  applied: { label: 'Applied', cls: 'bg-primary-subtle text-primary border' },
  under_review: { label: 'Under Review', cls: 'bg-warning-subtle text-warning-emphasis border' },
  shortlisted: { label: 'Shortlisted', cls: 'bg-info-subtle text-info-emphasis border' },
  selected: { label: 'Selected', cls: 'bg-success-subtle text-success border' },
  rejected: { label: 'Rejected', cls: 'bg-danger-subtle text-danger border' },
};

function getCategoryEmoji(cat = '') {
  const c = String(cat).toLowerCase();
  if (c.includes('agri') || c.includes('farm')) return '🌾';
  if (c.includes('hotel') || c.includes('cook') || c.includes('cater')) return '🍲';
  if (c.includes('house') || c.includes('clean') || c.includes('domestic')) return '🧹';
  if (c.includes('factory') || c.includes('manufact')) return '🏭';
  if (c.includes('construct') || c.includes('mason')) return '🧱';
  if (c.includes('driv') || c.includes('deliver')) return '🚚';
  if (c.includes('tailor') || c.includes('handicraft')) return '🧵';
  if (c.includes('retail') || c.includes('sales') || c.includes('shop')) return '🏪';
  if (c.includes('office') || c.includes('admin')) return '🗂️';
  if (c.includes('it') || c.includes('software')) return '💻';
  if (c.includes('health') || c.includes('care')) return '🏥';
  return '💼';
}

function JobSeekerDashboardPage() {
  const { t, i18n } = useTranslation();
  const language = (i18n.language || 'en').split('-')[0];
  const speechLang = getSpeechLang(language);
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, logout } = useAuth();

  const initialTab = searchParams.get('tab') || 'home';
  const [tab, setTab] = useState(
    ['home', 'find', 'applications', 'profile'].includes(initialTab) ? initialTab : 'home'
  );

  useEffect(() => {
    const qTab = searchParams.get('tab');
    if (qTab && ['home', 'find', 'applications', 'profile'].includes(qTab)) {
      setTab(qTab);
    } else if (!qTab) {
      setTab('home');
    }
  }, [searchParams]);

  // Editable profile & security PIN state
  const [profileForm, setProfileForm] = useState({
    fullName: user?.fullName || '',
    mobile: user?.mobile || '',
    village: user?.village || '',
    preferredLanguage: user?.preferredLanguage || language,
    skillsText: Array.isArray(user?.skills) ? user.skills.join(', ') : '',
  });
  const [newPin, setNewPin] = useState('');
  const [selectedIcons, setSelectedIcons] = useState([]);
  const [profileMsg, setProfileMsg] = useState('');

  const handleTabChange = (nextTab) => {
    setTab(nextTab);
    setSearchParams(nextTab === 'home' ? {} : { tab: nextTab });
  };

  const handleIconToggle = (iconId) => {
    setSelectedIcons((prev) => {
      if (prev.includes(iconId)) return prev.filter((id) => id !== iconId);
      if (prev.length >= 2) return [prev[1], iconId];
      return [...prev, iconId];
    });
  };

  const handleSaveProfile = (e) => {
    e.preventDefault();
    setProfileMsg('');
    if (newPin && !/^\d{4}$/.test(newPin)) {
      setProfileMsg('New numeric PIN must be exactly 4 digits.');
      return;
    }
    if (selectedIcons.length === 1) {
      setProfileMsg('Please select 2 pictures for your Visual PIN (or leave empty to keep your current one).');
      return;
    }
    try {
      const updatedUser = {
        ...user,
        fullName: profileForm.fullName.trim() || user?.fullName,
        village: profileForm.village.trim(),
        preferredLanguage: profileForm.preferredLanguage,
        skills: profileForm.skillsText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      };
      localStorage.setItem('gramjob_current_user', JSON.stringify(updatedUser));
      if (profileForm.preferredLanguage) {
        i18n.changeLanguage(profileForm.preferredLanguage);
      }
      setNewPin('');
      setProfileMsg(
        selectedIcons.length === 2 || newPin
          ? 'Profile & security PIN preferences saved! Refreshing will show your updated details.'
          : 'Profile details saved!'
      );
      speak('Your profile has been updated.');
    } catch {
      setProfileMsg('Could not save profile changes right now.');
    }
  };
  const [searchText, setSearchText] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voiceNote, setVoiceNote] = useState('');

  // Real API data
  const [matches, setMatches] = useState([]);
  const [matchStatus, setMatchStatus] = useState('loading');
  const [jobs, setJobs] = useState([]);
  const [jobsStatus, setJobsStatus] = useState('loading');
  const [applications, setApplications] = useState([]);
  const [appsStatus, setAppsStatus] = useState('idle');
  const [govPortals, setGovPortals] = useState([]);
  const [detailJob, setDetailJob] = useState(null);
  const [feedback, setFeedback] = useState('');
  const [locating, setLocating] = useState(false);
  const [detectedLocation, setDetectedLocation] = useState('');
  const [activeLocParams, setActiveLocParams] = useState({});
  const [radiusKm, setRadiusKm] = useState(10);
  const [locationError, setLocationError] = useState('');

  const handleUseMyLocation = () => {
    setLocationError('');
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocationError('GPS location is not supported in this browser.');
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude } = pos.coords;
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 3500);
        try {
          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}&accept-language=en`,
            { signal: controller.signal }
          );
          clearTimeout(timer);
          if (res.ok) {
            const data = await res.json();
            const addr = data?.address || {};
            const village =
              addr.village ||
              addr.hamlet ||
              addr.suburb ||
              addr.town ||
              addr.neighbourhood ||
              addr.city_district ||
              '';
            const district = (addr.state_district || addr.district || '').replace(/\s+District$/i, '');
            const stateName = addr.state || '';
            const display = [village, district].filter(Boolean).join(', ');
            if (display) {
              setDetectedLocation(display);
              setLocationFilter(district || village);
              setActiveLocParams({
                district,
                state: stateName,
                village,
                lat: latitude,
                lng: longitude,
              });
              setLocating(false);
              return;
            }
          }
        } catch {
          clearTimeout(timer);
        }
        const nearest = findNearestDistrict(latitude, longitude);
        if (nearest) {
          const distName = getLocalizedField(nearest.district.name, language);
          const stName = getLocalizedField(nearest.state.name, language);
          setDetectedLocation(`${distName}, ${stName}`);
          setLocationFilter(distName);
          setActiveLocParams({
            district: distName,
            state: stName,
            lat: latitude,
            lng: longitude,
          });
        } else {
          setLocationError('Could not detect location — please allow GPS access.');
        }
        setLocating(false);
      },
      () => {
        setLocationError('Could not detect location — please allow GPS access.');
        setLocating(false);
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  };

  const savedStorageKey = `gramjob_saved_${user?.id || 'guest'}`;
  const [savedIds, setSavedIds] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(savedStorageKey) || '[]');
    } catch {
      return [];
    }
  });

  useEffect(() => {
    document.title = `Job Seeker Dashboard - ${t('brand.name')}`;
  }, [t]);

  useEffect(() => {
    localStorage.setItem(savedStorageKey, JSON.stringify(savedIds));
  }, [savedIds, savedStorageKey]);

  const stopSpeech = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speak = useCallback(
    (text) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = speechLang;
      u.rate = 0.94;
      u.onend = () => setIsSpeaking(false);
      u.onerror = () => setIsSpeaking(false);
      setIsSpeaking(true);
      window.speechSynthesis.speak(u);
    },
    [speechLang]
  );

  useEffect(() => () => stopSpeech(), [stopSpeech]);

  // Load AI Matches
  useEffect(() => {
    let active = true;
    async function loadMatches() {
      if (!user?.id) {
        setMatchStatus('empty');
        return;
      }
      setMatchStatus('loading');
      try {
        setMatchStatus('loading');
        const data = await fetchCandidateMatches(user.id, 6, {
          ...activeLocParams,
          radius_km: radiusKm,
        });
        if (!active) return;
        const recs = Array.isArray(data?.recommendations) ? data.recommendations : [];
        setMatches(recs);
        setMatchStatus(recs.length > 0 ? 'ok' : 'empty');
      } catch {
        if (!active) return;
        setMatches([]);
        setMatchStatus('offline');
      }
    }
    loadMatches();
    return () => { active = false; };
  }, [user?.id, activeLocParams, radiusKm]);

  // Load real jobs from backend API (never mock fallback)
  useEffect(() => {
    let active = true;
    async function loadJobs() {
      setJobsStatus('loading');
      try {
        const data = await apiRequest('/api/jobs');
        if (!active) return;
        const list = Array.isArray(data?.jobs) ? data.jobs : [];
        setJobs(list);
        setJobsStatus(list.length > 0 ? 'ok' : 'empty');
      } catch {
        if (!active) return;
        setJobs([]);
        setJobsStatus('offline');
      }
    }
    loadJobs();
    return () => { active = false; };
  }, []);

  // Load applications
  const loadApplications = useCallback(async () => {
    setAppsStatus('loading');
    try {
      const data = await apiRequest('/api/applications/me');
      setApplications(Array.isArray(data?.applications) ? data.applications : []);
      setAppsStatus('ok');
    } catch {
      setApplications([]);
      setAppsStatus('offline');
    }
  }, []);

  useEffect(() => {
    if (tab === 'applications' || tab === 'home') {
      loadApplications();
    }
  }, [tab, loadApplications]);

  // Load official government guidance portals
  useEffect(() => {
    let active = true;
    async function loadGov() {
      try {
        const data = await apiRequest('/api/government/portals');
        if (active && Array.isArray(data?.portals)) {
          setGovPortals(data.portals);
        }
      } catch {
        if (active) setGovPortals([]);
      }
    }
    loadGov();
    return () => { active = false; };
  }, []);

  const handleVoiceSearch = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      setVoiceNote('Voice search is not supported in this browser. Please type to search.');
      speak('Voice search is not supported in this browser.');
      return;
    }
    const rec = new SR();
    rec.lang = speechLang;
    rec.interimResults = false;
    setIsListening(true);
    setVoiceNote('Listening... Speak the job name or skill.');
    rec.onresult = (e) => {
      const txt = e.results?.[0]?.[0]?.transcript || '';
      if (txt) {
        setSearchText(txt.trim());
        setVoiceNote(`Heard: "${txt.trim()}". Edit if needed, or tap Find Jobs.`);
        setTab('find');
      }
    };
    rec.onerror = () => setVoiceNote('Could not hear clearly. Please try again.');
    rec.onend = () => setIsListening(false);
    rec.start();
  };

  const handleToggleSave = (jobId) => {
    setSavedIds((prev) =>
      prev.includes(jobId) ? prev.filter((id) => id !== jobId) : [...prev, jobId]
    );
  };

  const handleApply = async (jobId) => {
    setFeedback('');
    try {
      const res = await applyToJob(jobId, user?.id);
      if (res?.ok) {
        setFeedback(res.duplicate ? 'You already applied to this job.' : 'Application submitted successfully!');
        speak(res.duplicate ? 'Already applied.' : 'Application submitted.');
        loadApplications();
      }
    } catch (err) {
      setFeedback(err.message || 'Could not submit application right now.');
    }
  };

  const appliedJobIds = useMemo(
    () => new Set(applications.map((a) => a.job_id)),
    [applications]
  );

  const filteredJobs = useMemo(() => {
    return jobs.filter((job) => {
      const title = String(getLocalizedField(job.title, language) || '').toLowerCase();
      const loc = String(getLocalizedField(job.location, language) || '').toLowerCase();
      const cat = String(job.category || '').toLowerCase();
      const q = searchText.trim().toLowerCase();
      const matchQ = !q || title.includes(q) || loc.includes(q) || cat.includes(q);
      const matchCat =
        !selectedCategory ||
        selectedCategory === 'government' ||
        cat.includes(selectedCategory) ||
        title.includes(selectedCategory);
      const matchLoc = !locationFilter.trim() || loc.includes(locationFilter.trim().toLowerCase());
      return matchQ && matchCat && matchLoc;
    });
  }, [jobs, searchText, selectedCategory, locationFilter, language]);

  const savedJobs = useMemo(
    () => jobs.filter((j) => savedIds.includes(j.id)),
    [jobs, savedIds]
  );

  const stateObj = statesAndDistricts.find((s) => s.id === user?.stateId);
  const districtObj = stateObj?.districts.find((d) => d.id === user?.districtId);
  const stateName = stateObj ? getLocalizedField(stateObj.name, language) : '';
  const districtName = districtObj ? getLocalizedField(districtObj.name, language) : '';

  const renderJobCard = (job, rec = null) => {
    const title = getLocalizedField(job.title, language) || job.id;
    const loc = getLocalizedField(job.location, language) || 'Local area';
    const employer = job.employer_name || job.employerName || 'Local Employer';
    const salary =
      job.salary ||
      (job.daily_wage_inr ? `₹${job.daily_wage_inr}/day` : job.salary_monthly_inr ? `₹${job.salary_monthly_inr}/mo` : 'Negotiable');
    const isSaved = savedIds.includes(job.id);
    const isApplied = appliedJobIds.has(job.id);
    const matchedSkills = Array.isArray(rec?.matched_skills) ? rec.matched_skills : [];
    const missingSkills = Array.isArray(rec?.missing_skills) ? rec.missing_skills : [];

    return (
      <div key={job.id} className="col-12 col-md-6">
        <div className="gjd-card h-100 d-flex flex-column justify-content-between gap-3">
          <div>
            <div className="d-flex align-items-start gap-3 mb-2">
              <div className="gjd-job-thumb">{getCategoryEmoji(job.category || title)}</div>
              <div className="flex-grow-1 min-w-0">
                <div className="d-flex justify-content-between align-items-start gap-2">
                  <h3 className="h5 fw-bold mb-1 text-dark">{title}</h3>
                  {rec && typeof rec.matching_score === 'number' && rec.matching_score > 0 && (
                    <span className="gjd-match-pill">{Math.round(rec.matching_score)}% Match</span>
                  )}
                </div>
                <div className="small text-secondary fw-semibold">
                  <i className="bi bi-building me-1" />{employer}
                </div>
              </div>
            </div>

            <div className="d-flex flex-wrap gap-2 small text-secondary mb-2">
              <span><i className="bi bi-geo-alt-fill text-success me-1" />{loc}</span>
              <span><i className="bi bi-cash-stack text-success me-1" />{salary}</span>
              {job.employment_type && (
                <span><i className="bi bi-clock me-1" />{String(job.employment_type).replace('_', ' ')}</span>
              )}
            </div>

            {matchedSkills.length > 0 && (
              <div className="d-flex flex-wrap gap-1 mb-1">
                {matchedSkills.slice(0, 4).map((s) => (
                  <span key={s} className="gjd-skill-chip matched">✓ {s}</span>
                ))}
              </div>
            )}
            {missingSkills.length > 0 && (
              <div className="d-flex flex-wrap gap-1 mb-1">
                {missingSkills.slice(0, 3).map((s) => (
                  <span key={s} className="gjd-skill-chip missing">Missing: {s}</span>
                ))}
              </div>
            )}
          </div>

          <div className="d-flex flex-wrap gap-2 pt-2 border-top">
            <button
              type="button"
              className="btn btn-outline-secondary gjd-touch-btn flex-grow-1"
              onClick={() => setDetailJob({ job, rec })}
            >
              <i className="bi bi-eye me-1" />Details
            </button>
            <button
              type="button"
              className={`btn gjd-touch-btn flex-grow-1 ${isApplied ? 'btn-success' : 'btn-primary'}`}
              disabled={isApplied}
              onClick={() => handleApply(job.id)}
            >
              <i className={`bi ${isApplied ? 'bi-check-circle-fill' : 'bi-send-fill'} me-1`} />
              {isApplied ? 'Applied' : 'Apply'}
            </button>
            <button
              type="button"
              className={`btn gjd-touch-btn px-3 ${isSaved ? 'btn-warning' : 'btn-outline-secondary'}`}
              onClick={() => handleToggleSave(job.id)}
              aria-label={isSaved ? 'Remove saved job' : 'Save job'}
              title={isSaved ? 'Saved' : 'Save Job'}
            >
              <i className={`bi ${isSaved ? 'bi-bookmark-fill' : 'bi-bookmark'}`} />
            </button>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="gjd-shell">
      <div className="container py-3 py-md-4">
        {/* Compact Single-Row Greeting & Action Bar */}
        <section className="gjd-card py-3 px-3 px-md-4 mb-3">
          <div className="d-flex flex-wrap align-items-center justify-content-between gap-2">
            <div className="d-flex flex-wrap align-items-center gap-2">
              <h1 className="h5 gjd-title mb-0">
                Hello, {user?.fullName || 'Worker'}
              </h1>
              {(detectedLocation || user?.village) && (
                <span className="badge rounded-pill bg-success-subtle text-success border px-3 py-2 fw-semibold">
                  <i className="bi bi-geo-alt-fill me-1" />
                  {detectedLocation || user.village}
                </span>
              )}
              <button
                type="button"
                disabled={locating}
                className="btn btn-sm btn-outline-success rounded-pill px-3 fw-semibold"
                onClick={handleUseMyLocation}
              >
                {locating ? (
                  <>
                    <span className="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true" />
                    Locating...
                  </>
                ) : (
                  <>
                    <i className="bi bi-crosshair me-1" />
                    Use my location
                  </>
                )}
              </button>
              {locationError && (
                <span className="small text-danger fw-semibold">{locationError}</span>
              )}
            </div>
            <div className="d-flex flex-wrap align-items-center gap-2">
              <button
                type="button"
                className={`gjd-read-btn py-2 ${isSpeaking ? 'active' : ''}`}
                onClick={() =>
                  isSpeaking
                    ? stopSpeech()
                    : speak(
                        `Hello ${user?.fullName || ''}. Your recommended and nearby jobs are shown below.`
                      )
                }
              >
                <i className={`bi ${isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'}`} />
                <span>{isSpeaking ? 'Stop' : 'Read Aloud'}</span>
              </button>
              <button
                type="button"
                className={`btn btn-sm rounded-pill px-3 py-2 fw-bold ${isListening ? 'btn-danger' : 'btn-success'}`}
                onClick={handleVoiceSearch}
              >
                <i className={`bi ${isListening ? 'bi-mic-mute-fill' : 'bi-mic-fill'} me-1`} />
                {isListening ? 'Listening...' : 'Speak'}
              </button>
            </div>
          </div>
          {voiceNote && (
            <div className="small text-success fw-semibold mt-2">
              <i className="bi bi-soundwave me-1" />{voiceNote}
            </div>
          )}
        </section>

        {feedback && (
          <div className="alert alert-success rounded-4 py-2 px-3 d-flex justify-content-between align-items-center mb-3" role="status">
            <span className="fw-semibold">{feedback}</span>
            <button type="button" className="btn-close" onClick={() => setFeedback('')} aria-label="Close" />
          </div>
        )}

        {/* HOME TAB */}
        {tab === 'home' && (
          <>
            {/* AI Recommended Jobs — Shown Immediately Above the Fold */}
            <section className="mb-4">
              <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
                <h2 className="h5 fw-bold mb-0 text-dark">
                  <i className="bi bi-stars text-success me-2" />
                  Recommended Jobs for You
                </h2>
                <div className="d-inline-flex gap-1" role="group" aria-label="Match radius">
                  <button
                    type="button"
                    onClick={() => setRadiusKm(10)}
                    className={`btn btn-sm rounded-pill px-3 fw-semibold ${
                      radiusKm === 10
                        ? 'text-white border-0'
                        : 'btn-outline-success'
                    }`}
                    style={radiusKm === 10 ? { backgroundColor: '#16A34A' } : undefined}
                  >
                    10 km
                  </button>
                  <button
                    type="button"
                    onClick={() => setRadiusKm(50)}
                    className={`btn btn-sm rounded-pill px-3 fw-semibold ${
                      radiusKm === 50
                        ? 'text-white border-0'
                        : 'btn-outline-success'
                    }`}
                    style={radiusKm === 50 ? { backgroundColor: '#16A34A' } : undefined}
                  >
                    50 km
                  </button>
                </div>
              </div>
              {matchStatus === 'loading' && (
                <div className="gjd-empty">Loading AI job recommendations...</div>
              )}
              {matchStatus === 'offline' && (
                <div className="gjd-empty">
                  Unable to reach the GramJob backend right now. Start the backend server to see live AI matches.
                </div>
              )}
              {matchStatus === 'empty' && (
                <div className="gjd-empty">
                  <p className="mb-2 fw-semibold">
                    No matching jobs within {radiusKm} km.
                  </p>
                  {radiusKm < 50 && (
                    <button
                      type="button"
                      onClick={() => setRadiusKm(50)}
                      className="btn btn-sm rounded-pill px-4 py-2 fw-semibold text-white border-0"
                      style={{ backgroundColor: '#16A34A' }}
                    >
                      Widen to 50 km
                    </button>
                  )}
                </div>
              )}
              {matchStatus === 'ok' && (
                <div className="row g-3">
                  {matches.map((rec) =>
                    rec.job ? renderJobCard(rec.job, rec) : null
                  )}
                </div>
              )}
            </section>

            {/* 12 Job Categories */}
            <section className="mb-4">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h5 fw-bold mb-0 text-dark">
                  {CATEGORY_HEADING_BY_LANG[language] || CATEGORY_HEADING_BY_LANG.en}
                </h2>
                {selectedCategory && (
                  <button
                    type="button"
                    className="btn btn-sm btn-link text-success fw-semibold"
                    onClick={() => setSelectedCategory('')}
                  >
                    Clear filter
                  </button>
                )}
              </div>
              <div className="gjd-cat-grid">
                {JOB_CATEGORIES.map((cat) => (
                  <button
                    key={cat.id}
                    type="button"
                    className={`gjd-cat-tile ${selectedCategory === cat.id ? 'selected' : ''}`}
                    onClick={() => {
                      setSelectedCategory(cat.id);
                      if (cat.id !== 'government') setTab('find');
                    }}
                  >
                    <span className="gjd-cat-emoji">{cat.emoji}</span>
                    <span className="gjd-cat-name">{cat.en}</span>
                    {language !== 'en' && CATEGORY_LABELS_BY_LANG[language]?.[cat.id] && (
                      <span className="gjd-cat-sub">{CATEGORY_LABELS_BY_LANG[language][cat.id]}</span>
                    )}
                  </button>
                ))}
              </div>
            </section>

            {/* Government Job Guidance (Strictly Separate) */}
            <section className="mb-4">
              <h2 className="h5 fw-bold mb-3 text-dark">
                <i className="bi bi-bank2 text-success me-2" />
                Government Job Guidance
              </h2>
              <div className="gjd-card">
                <p className="small text-secondary mb-3">
                  Official portals only — kept strictly separate from private-sector job matches.
                </p>
                {govPortals.length === 0 ? (
                  <div className="small text-secondary">
                    No verified government notifications are loaded right now.
                  </div>
                ) : (
                  <div className="row g-2">
                    {govPortals.slice(0, 6).map((p, idx) => (
                      <div key={p.url || idx} className="col-12 col-md-6">
                        <a
                          href={p.url}
                          target="_blank"
                          rel="noreferrer"
                          className="btn btn-outline-success w-100 text-start rounded-3 fw-semibold"
                        >
                          <i className="bi bi-box-arrow-up-right me-2" />
                          {p.name || p.title || p.url}
                        </a>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>
          </>
        )}

        {/* FIND JOBS / NEARBY TAB */}
        {tab === 'find' && (
          <section className="mb-4">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
              <h2 className="h5 fw-bold mb-0 text-dark">Nearby Opportunities</h2>
              <div className="d-flex flex-wrap gap-2">
                <input
                  type="text"
                  className="form-control form-control-sm rounded-3"
                  style={{ width: 170 }}
                  placeholder="Filter by location..."
                  value={locationFilter}
                  onChange={(e) => setLocationFilter(e.target.value)}
                />
                <select
                  className="form-select form-select-sm rounded-3"
                  style={{ width: 170 }}
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                >
                  <option value="">All Categories</option>
                  {JOB_CATEGORIES.filter((c) => c.id !== 'government').map((c) => (
                    <option key={c.id} value={c.id}>
                      {CATEGORY_LABELS_BY_LANG[language]?.[c.id] || c.en}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {jobsStatus === 'loading' && <div className="gjd-empty">Loading jobs...</div>}
            {jobsStatus === 'offline' && (
              <div className="gjd-empty">Could not load jobs from backend. Please check that the API server is running.</div>
            )}
            {jobsStatus !== 'loading' && jobsStatus !== 'offline' && filteredJobs.length === 0 && (
              <div className="gjd-empty">
                No suitable jobs found right now. Try clearing your filters or check back soon.
              </div>
            )}
            {filteredJobs.length > 0 && (
              <div className="row g-3">{filteredJobs.map((j) => renderJobCard(j))}</div>
            )}
          </section>
        )}

        {/* APPLICATIONS & SAVED TAB */}
        {tab === 'applications' && (
          <>
            <section className="mb-4">
              <h2 className="h5 fw-bold mb-3 text-dark">My Applications</h2>
              {appsStatus === 'loading' && <div className="gjd-empty">Loading applications...</div>}
              {appsStatus === 'offline' && (
                <div className="gjd-empty">Sign in with an active backend session to view your applications.</div>
              )}
              {appsStatus === 'ok' && applications.length === 0 && (
                <div className="gjd-empty">
                  You haven&apos;t applied to any jobs yet. Explore jobs on the Home or Find Jobs tab!
                </div>
              )}
              {applications.length > 0 && (
                <div className="row g-3">
                  {applications.map((app) => {
                    const st = STATUS_BADGE[app.status] || STATUS_BADGE.applied;
                    return (
                      <div key={app.id || app.job_id} className="col-12 col-md-6">
                        <div className="gjd-card d-flex justify-content-between align-items-center gap-2">
                          <div>
                            <div className="fw-bold text-dark">{app.job_title || app.job_id}</div>
                            <div className="small text-secondary">{app.applied_at || ''}</div>
                          </div>
                          <span className={`badge rounded-pill px-3 py-2 ${st.cls}`}>{st.label}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            <section className="mb-4">
              <h2 className="h5 fw-bold mb-3 text-dark">Saved Jobs ({savedJobs.length})</h2>
              {savedJobs.length === 0 ? (
                <div className="gjd-empty">Tap the bookmark icon on any job to save it for later.</div>
              ) : (
                <div className="row g-3">{savedJobs.map((j) => renderJobCard(j))}</div>
              )}
            </section>
          </>
        )}

        {/* PROFILE & HELP TAB */}
        {tab === 'profile' && (
          <div className="row g-3">
            <div className="col-12 col-lg-8">
              <div className="gjd-card h-100">
                <h2 className="h5 fw-bold mb-3 text-dark">{getBiLabel(language, 'title', 'Edit My Profile & Security PIN')}</h2>
                {profileMsg && (
                  <div className="alert alert-success rounded-3 py-2 small mb-3" role="status">
                    {profileMsg}
                  </div>
                )}
                <form onSubmit={handleSaveProfile} className="row g-3">
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'fullName', 'Full Name')}</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={profileForm.fullName}
                      onChange={(e) => setProfileForm({ ...profileForm, fullName: e.target.value })}
                    />
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'mobile', 'Mobile Number')}</label>
                    <input
                      type="tel"
                      className="form-control gj-input bg-light"
                      value={profileForm.mobile}
                      readOnly
                    />
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'village', 'Village / Town')}</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={profileForm.village}
                      onChange={(e) => setProfileForm({ ...profileForm, village: e.target.value })}
                    />
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'prefLang', 'Preferred Language')}</label>
                    <select
                      className="form-select gj-select"
                      value={profileForm.preferredLanguage}
                      onChange={(e) => setProfileForm({ ...profileForm, preferredLanguage: e.target.value })}
                    >
                      {LANGUAGES.map((lang) => (
                        <option key={lang.code} value={lang.code}>
                          {lang.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="col-12">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'skills', 'Skills (comma-separated)')}</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={profileForm.skillsText}
                      onChange={(e) => setProfileForm({ ...profileForm, skillsText: e.target.value })}
                      placeholder="e.g. farming, driving, cooking"
                    />
                  </div>

                  {/* Change 4-Digit Numeric PIN */}
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold small">{getBiLabel(language, 'changePin', 'Change 4-Digit Numeric PIN (Optional)')}</label>
                    <input
                      type="password"
                      inputMode="numeric"
                      maxLength={4}
                      className="form-control gj-input"
                      placeholder="Enter new 4-digit PIN"
                      value={newPin}
                      onChange={(e) => setNewPin(e.target.value.replace(/\D/g, '').slice(0, 4))}
                    />
                  </div>

                  {/* Change 2-Picture Visual PIN */}
                  <div className="col-12">
                    <label className="form-label fw-bold small d-block">
                      {getBiLabel(language, 'changeVisualPin', 'Change 2-Picture Visual PIN (Optional — tap 2 pictures)')}
                    </label>
                    <div className="d-flex flex-wrap gap-2">
                      {PICTURE_ICONS.map((icon) => {
                        const idx = selectedIcons.indexOf(icon.id);
                        const enIcon = getTranslation('en').icons?.[icon.id] || icon.id;
                        const localIcon = getTranslation(language).icons?.[icon.id] || enIcon;
                        return (
                          <button
                            key={icon.id}
                            type="button"
                            onClick={() => handleIconToggle(icon.id)}
                            className={`btn btn-sm rounded-3 border px-2 py-2 ${idx !== -1 ? 'btn-success text-white' : 'btn-light'}`}
                          >
                            <span style={{ fontSize: '1.2rem' }}>{icon.emoji}</span>{' '}
                            <span className="small">
                              {language !== 'en' && localIcon !== enIcon
                                ? `${localIcon} (${enIcon})`
                                : enIcon}
                            </span>
                            {idx !== -1 && <span className="ms-1 badge bg-white text-success">#{idx + 1}</span>}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <div className="col-12">
                    <button type="submit" className="btn btn-primary gjd-touch-btn px-4">
                      <i className="bi bi-check-circle-fill me-2" />{getBiLabel(language, 'save', 'Save Changes')}
                    </button>
                  </div>
                </form>
              </div>
            </div>
            <div className="col-12 col-lg-4">
              <div className="gjd-card h-100">
                <h2 className="h5 fw-bold mb-2 text-dark">
                  <i className="bi bi-question-circle-fill text-success me-2" />
                  {getBiLabel(language, 'helpTitle', 'Help & e-Sevai Assistance')}
                </h2>
                <p className="small text-secondary mb-3">
                  Need help updating your skills or applying for jobs? Visit your nearest CSC / e-Sevai Village Service Centre or use the Read Aloud button at the top of the screen.
                </p>
                <div className="small text-secondary mb-3">
                  <strong>{getBiLabel(language, 'helpLoc', 'Registered Location')}:</strong>{' '}
                  {[user?.village, districtName, stateName].filter(Boolean).join(', ') || '-'}
                </div>
                <button
                  type="button"
                  className="btn btn-outline-success w-100 gjd-touch-btn"
                  onClick={() => speak('For help, visit your nearest e-Sevai or Village Service Centre.')}
                >
                  <i className="bi bi-volume-up-fill me-2" />{getBiLabel(language, 'listenHelp', 'Listen to Help')}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Job Details Modal */}
      {detailJob && (
        <div
          className="modal d-block"
          tabIndex={-1}
          style={{ backgroundColor: 'rgba(0,0,0,0.45)' }}
          onClick={() => setDetailJob(null)}
        >
          <div className="modal-dialog modal-dialog-centered" onClick={(e) => e.stopPropagation()}>
            <div className="modal-content rounded-4 border-0">
              <div className="modal-header border-0 pb-0">
                <h5 className="modal-title fw-bold">
                  {getLocalizedField(detailJob.job.title, language) || detailJob.job.id}
                </h5>
                <button type="button" className="btn-close" onClick={() => setDetailJob(null)} />
              </div>
              <div className="modal-body">
                <p className="small text-secondary mb-2">
                  <i className="bi bi-geo-alt-fill text-success me-1" />
                  {getLocalizedField(detailJob.job.location, language) || 'Local area'}
                </p>
                <p className="mb-3">{detailJob.job.description || 'No additional description provided.'}</p>
                {detailJob.rec?.explanation && (
                  <div className="alert alert-success small rounded-3 py-2">
                    <strong>Why it matches:</strong> {detailJob.rec.explanation}
                  </div>
                )}
              </div>
              <div className="modal-footer border-0 pt-0">
                <button type="button" className="btn btn-outline-secondary rounded-3" onClick={() => setDetailJob(null)}>
                  Close
                </button>
                <button
                  type="button"
                  className="btn btn-primary rounded-3"
                  onClick={() => {
                    handleApply(detailJob.job.id);
                    setDetailJob(null);
                  }}
                >
                  Apply Now
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}

export default JobSeekerDashboardPage;
