// ============================================
// WORKCONNECT v4 — API-BACKED CLIENT (HTML + NODE.JS + PYTHON SQLITE)
// ============================================
const API_BASE = window.location.protocol === 'file:' ? 'http://localhost:3000/api' : '/api';

const STATE = {
  user: null,
  stats: {},
  jobs: [],
  smartMatches: [],
  applications: [],
  savedJobIds: [],
  savedJobs: [],
  offers: [],
  messages: [],
  notifications: []
};

async function apiRequest(method, endpoint, body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' }
  };
  if (body !== null) opts.body = JSON.stringify(body);
  let res;
  try {
    res = await fetch(`${API_BASE}${endpoint}`, opts);
  } catch (err) {
    throw new Error('Cannot reach WorkConnect server. Run "npm start" first.');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// ---------- i18n (Translations) ----------
const I18N = {
  en: { nav_features:"Features", nav_how:"How it Works", nav_login:"Login", nav_start:"Get Started", hero_badge:"#1 Worker Platform", hero_h1a:"Connect. Work.", hero_h1b:"Succeed.", hero_p:"The modern platform connecting skilled workers with managers. Post jobs, hire talent, and grow your career — all in one place.", hero_start:"Get Started", hero_login:"Login", stat_workers:"Workers", stat_managers:"Managers", stat_jobs:"Jobs Posted", cat_construction:"Construction", cat_plumbing:"Plumbing", cat_electrician:"Electrician", cat_painting:"Painting", feat_label:"Why Us", feat_h2:"Why Choose WorkConnect?", feat_sub:"Built for workers who take pride in their craft", feat1_t:"Instant Connect", feat1_d:"Connect directly with employers and workers in seconds.", feat2_t:"Trusted & Secure", feat2_d:"Verified profiles, secure messaging, and full privacy.", feat3_t:"Direct Messaging", feat3_d:"Two-way chat between workers and managers.", feat4_t:"Track Progress", feat4_d:"Monitor applications and recruitment in real-time.", how_label:"Simple Steps", how_h2:"How it Works", how_sub:"Get started in under 2 minutes", step1_t:"Register", step1_d:"Sign up as Worker or Manager", step2_t:"Complete Profile", step2_d:"Add your skills and preferences", step3_t:"Connect", step3_d:"Find jobs or post opportunities", step4_t:"Get Hired", step4_d:"Start working together", login_h:"Welcome Back", login_sub:"Login to continue", lbl_email:"Email", lbl_email_phone:"Email or Phone Number", lbl_password:"Password", forgot:"Forgot Password?", btn_login:"Login", no_acc:"Don't have an account?", btn_register:"Register", signup_h:"Create Account", signup_sub:"Choose your role to continue", role_worker:"Worker", role_manager:"Manager", have_acc:"Already have an account?", btn_login_link:"Login", wr_h:"Worker Sign Up", wr_sub:"Find jobs that match your skills", mr_h:"Manager Sign Up", mr_sub:"Post jobs & hire skilled workers", lbl_fullname:"Full Name *", lbl_mobile:"Mobile Number *", lbl_jobrole:"Job Role *", lbl_worktype:"Work Type *", lbl_experience:"Experience *", lbl_state:"State *", lbl_district:"District *", lbl_city:"City *", lbl_timing:"Work Timings *", lbl_education:"Education (Optional)", lbl_workers_needed:"Workers Required *", wt_full:"Full Time", wt_part:"Part Time", wt_contract:"Contract", wt_daily:"Daily Wage", exp_fresher:"Fresher", btn_create:"Create Account", forgot_h:"Reset Password", forgot_sub:"Enter your registered email to receive an OTP", btn_send_otp:"Send OTP", lbl_otp:"Enter 6-Digit OTP", lbl_newpass:"New Password", btn_reset:"Reset Password", back_login:"Back to Login", welcome_prefix:"Welcome,", menu_dashboard:"Dashboard", menu_find_jobs:"Find Jobs", menu_applications:"Applications", menu_saved:"Saved Jobs", menu_offers:"Job Offers", menu_messages:"Messages", menu_skill_test:"Skill Test", menu_wage_estimator:"Wage Estimator", menu_referrals:"Referrals", menu_account:"Account", menu_logout:"Logout", menu_post_job:"Post a Job", menu_my_jobs:"My Job Posts", menu_client_requests:"Client Requests", menu_accepted_workers:"Accepted Workers", stat_available:"Available Jobs", stat_applied:"Applied", stat_pending:"Pending", stat_accepted:"Accepted", stat_rejected:"Rejected", stat_saved:"Saved Jobs", stat_active_jobs:"Active Jobs", stat_pending_review:"Pending Review", rec_jobs_ai:"Recommended Jobs (AI Match)", view_all:"View All", recent_activity:"Recent Activity", trust_score:"Trust Score", profile_completion:"Profile Completion", complete_profile:"Complete Profile", smart_matches:"Smart Matches", notifications:"Notifications", btn_search:"Search", btn_browse_all:"Browse All", my_applications:"My Applications", conversations:"Conversations", select_conversation:"Select a conversation", select_contact_msg:"Select a contact to start messaging", skill_cert_test:"Skill Certification Test", daily_wage_est:"Daily Wage Estimator", wage_sub:"Estimate expected daily wages based on your job role and city.", wage_sub_mgr:"Estimate market daily wages when budgeting for new hires.", lbl_jobrole_plain:"Job Role", lbl_city_plain:"City", btn_estimate_wage:"Estimate Wage", wage_range_lbl:"Estimated Daily Wage Range", referral_program:"Referral Program", your_ref_code:"Your Referral Code", ref_sub:"Share your code with friends. Earn 50 points when they apply it!", total_ref_points:"Total Referral Points", have_ref_code:"Have a Referral Code?", btn_apply:"Apply", account_settings:"Account Settings", lbl_fullname_plain:"Full Name", lbl_mobile_plain:"Mobile Number", lbl_jobroles_csv:"Job Roles (comma separated)", lbl_worktype_plain:"Work Type", lbl_experience_plain:"Experience", lbl_state_plain:"State", lbl_district_plain:"District", lbl_education_plain:"Education", save_profile:"Save Profile", switch_to_manager:"Switch to Manager", switch_to_worker:"Switch to Worker", post_new_job:"Post a New Job", post_new_job_short:"Post New Job", lbl_job_title:"Job Title *", lbl_exp_needed:"Experience Needed *", post_job:"Post Job" },
  te: { nav_features:"ఫీచర్లు", nav_how:"ఎలా పనిచేస్తుంది", nav_login:"లాగిన్", nav_start:"ప్రారంభించండి", hero_badge:"#1 వర్కర్ ప్లాట్ఫారమ్", hero_h1a:"కనెక్ట్ అవ్వండి. పని చేయండి.", hero_h1b:"విజయవంతం అవ్వండి.", hero_p:"నైపుణ్యం ఉన్న కార్మికులను మేనేజర్లతో కలిపే ఆధునిక వేదిక. ఉద్యోగాలు పోస్ట్ చేయండి, ప్రతిభను నియమించుకోండి మరియు మీ కెరీర్ను పెంచుకోండి.", hero_start:"ప్రారంభించండి", hero_login:"లాగిన్", stat_workers:"కార్మికులు", stat_managers:"మేనేజర్లు", stat_jobs:"ఉద్యోగాలు", cat_construction:"నిర్మాణం", cat_plumbing:"ప్లంబింగ్", cat_electrician:"ఎలక్ట్రీషియన్", cat_painting:"పెయింటింగ్", feat_label:"మా ప్రత్యేకత", feat_h2:"WorkConnect ఎందుకు ఎంచుకోవాలి?", feat_sub:"తమ పనిపై గర్వపడే కార్మికుల కోసం", feat1_t:"తక్షణ కనెక్షన్", feat1_d:"యజమానులు మరియు కార్మికులతో నేరుగా కనెక్ట్ అవ్వండి.", feat2_t:"నమ్మకమైన & సురక్షితం", feat2_d:"ధృవీకరించిన ప్రొఫైల్లు, సురక్షిత మెసేజింగ్ మరియు పూర్తి గోప్యత.", feat3_t:"నేరు మెసేజింగ్", feat3_d:"కార్మికులు మరియు మేనేజర్ల మధ్య ద్విముఖ చాట్.", feat4_t:"ప్రగతిని ట్రాక్ చేయండి", feat4_d:"దరఖాస్తులు మరియు నియామకాన్ని నిజ-సమయంలో పర్యవేక్షించండి.", how_label:"సులభ దశలు", how_h2:"ఎలా పనిచేస్తుంది", how_sub:"2 నిమిషాల్లో ప్రారంభించండి", step1_t:"నమోదు", step1_d:"వర్కర్ లేదా మేనేజర్గా సైన్ అప్ చేయండి", step2_t:"ప్రొఫైల్ పూర్తి చేయండి", step2_d:"మీ నైపుణ్యాలు మరియు ప్రాధాన్యతలను జోడించండి", step3_t:"కనెక్ట్ అవ్వండి", step3_d:"ఉద్యోగాలు కనుగొనండి లేదా అవకాశాలను పోస్ట్ చేయండి", step4_t:"నియామకం పొందండి", step4_d:"కలిసి పని చేయడం ప్రారంభించండి", login_h:"తిరిగి స్వాగతం", login_sub:"కొనసాగించడానికి లాగిన్ అవ్వండి", lbl_email:"ఇమెయిల్", lbl_email_phone:"ఇమెయిల్ లేదా ఫోన్ నంబర్", lbl_password:"పాస్వర్డ్", forgot:"పాస్వర్డ్ మర్చిపోయారా?", btn_login:"లాగిన్", no_acc:"ఖాతా లేదా?", btn_register:"నమోదు చేయండి", signup_h:"ఖాతా సృష్టించండి", signup_sub:"కొనసాగించడానికి మీ పాత్రను ఎంచుకోండి", role_worker:"వర్కర్", role_manager:"మేనేజర్", have_acc:"ఇప్పటికే ఖాతా ఉందా?", btn_login_link:"లాగిన్", wr_h:"వర్కర్ సైన్ అప్", wr_sub:"మీ నైపుణ్యాలకు సరిపోయే ఉద్యోగాలను కనుగొనండి", mr_h:"మేనేజర్ సైన్ అప్", mr_sub:"ఉద్యోగాలు పోస్ట్ చేయండి & నైపుణ్యం ఉన్న కార్మికులను నియమించుకోండి", lbl_fullname:"పూర్తి పేరు *", lbl_mobile:"మొబైల్ నంబర్ *", lbl_jobrole:"ఉద్యోగ పాత్ర *", lbl_worktype:"పని రకం *", lbl_experience:"అనుభవం *", lbl_state:"రాష్ట్రం *", lbl_district:"జిల్లా *", lbl_city:"నగరం *", lbl_timing:"పని సమయాలు *", lbl_education:"విద్య (ఐచ్ఛికం)", lbl_workers_needed:"అవసరమైన కార్మికులు *", wt_full:"పూర్తి సమయం", wt_part:"పార్ట్ టైమ్", wt_contract:"కాంట్రాక్ట్", wt_daily:"రోజువారీ వేతనం", exp_fresher:"ప్రొఫెషనల్ కాదు", btn_create:"ఖాతా సృష్టించండి", forgot_h:"పాస్వర్డ్ రీసెట్", forgot_sub:"OTP పొందడానికి మీ నమోదు చేసిన ఇమెయిల్ నమోదు చేయండి", btn_send_otp:"OTP పంపండి", lbl_otp:"6-అంకెల OTP నమోదు చేయండి", lbl_newpass:"కొత్త పాస్వర్డ్", btn_reset:"పాస్వర్డ్ రీసెట్", back_login:"లాగిన్కు తిరిగి వెళ్ళండి", welcome_prefix:"స్వాగతం,", menu_dashboard:"డాష్‌బోర్డ్", menu_find_jobs:"ఉద్యోగాలు వెతకండి", menu_applications:"దరఖాస్తులు", menu_saved:"సేవ్ చేసినవి", menu_offers:"ఉద్యోగ ఆఫర్లు", menu_messages:"సందేశాలు", menu_skill_test:"స్కిల్ టెస్ట్", menu_wage_estimator:"వేతన అంచనా", menu_referrals:"రిఫరల్స్", menu_account:"ఖాతా", menu_logout:"లాగ్అవుట్", menu_post_job:"ఉద్యోగం పోస్ట్ చేయండి", menu_my_jobs:"నా ఉద్యోగ పోస్ట్‌లు", menu_client_requests:"క్లయింట్ అభ్యర్థనలు", menu_accepted_workers:"ఆమోదించిన కార్మికులు", stat_available:"అందుబాటులో ఉన్న ఉద్యోగాలు", stat_applied:"దరఖాస్తు", stat_pending:"పెండింగ్", stat_accepted:"ఆమోదించినవి", stat_rejected:"తిరస్కరించినవి", stat_saved:"సేవ్ చేసిన ఉద్యోగాలు", stat_active_jobs:"యాక్టివ్ ఉద్యోగాలు", stat_pending_review:"సమీక్షలో ఉన్నాయి", rec_jobs_ai:"సిఫార్సు చేసిన ఉద్యోగాలు (AI మ్యాచ్)", view_all:"అన్నీ చూడండి", recent_activity:"ఇటీవలి కార్యకలాపం", trust_score:"నమ్మక స్కోరు", profile_completion:"ప్రొఫైల్ పూర్తి", complete_profile:"ప్రొఫైల్ పూర్తి చేయండి", smart_matches:"స్మార్ట్ మ్యాచ్‌లు", notifications:"నోటిఫికేషన్లు", btn_search:"వెతకండి", btn_browse_all:"అన్నీ చూడండి", my_applications:"నా దరఖాస్తులు", conversations:"సంభాషణలు", select_conversation:"సంభాషణను ఎంచుకోండి", select_contact_msg:"సందేశం పంపడానికి కాంటాక్ట్‌ను ఎంచుకోండి", skill_cert_test:"నైపుణ్య ధృవీకరణ పరీక్ష", daily_wage_est:"రోజువారీ వేతన అంచనా", wage_sub:"మీ ఉద్యోగ పాత్ర మరియు నగరం ఆధారంగా రోజువారీ వేతనాన్ని అంచనా వేయండి.", wage_sub_mgr:"కొత్త నియామకాల బడ్జెట్ కోసం రోజువారీ వేతనాన్ని అంచనా వేయండి.", lbl_jobrole_plain:"ఉద్యోగ పాత్ర", lbl_city_plain:"నగరం", btn_estimate_wage:"వేతనం అంచనా వేయండి", wage_range_lbl:"అంచనా వేసిన రోజువారీ వేతనం", referral_program:"రిఫరల్ ప్రోగ్రామ్", your_ref_code:"మీ రిఫరల్ కోడ్", ref_sub:"మీ కోడ్‌ను స్నేహితులతో పంచుకోండి. వారు ఉపయోగిస్తే 50 పాయింట్లు పొందండి!", total_ref_points:"మొత్తం రిఫరల్ పాయింట్లు", have_ref_code:"రిఫరల్ కోడ్ ఉందా?", btn_apply:"వర్తింపజేయండి", account_settings:"ఖాతా సెట్టింగ్‌లు", lbl_fullname_plain:"పూర్తి పేరు", lbl_mobile_plain:"మొబైల్ నంబర్", lbl_jobroles_csv:"ఉద్యోగ పాత్రలు (కామాతో)", lbl_worktype_plain:"పని రకం", lbl_experience_plain:"అనుభవం", lbl_state_plain:"రాష్ట్రం", lbl_district_plain:"జిల్లా", lbl_education_plain:"విద్య", save_profile:"ప్రొఫైల్ సేవ్ చేయండి", switch_to_manager:"మేనేజర్‌గా మారండి", switch_to_worker:"వర్కర్‌గా మారండి", post_new_job:"కొత్త ఉద్యోగం పోస్ట్ చేయండి", post_new_job_short:"కొత్త ఉద్యోగం పోస్ట్", lbl_job_title:"ఉద్యోగ శీర్షిక *", lbl_exp_needed:"అవసరమైన అనుభవం *", post_job:"ఉద్యోగం పోస్ట్ చేయండి" },
  hi: { nav_features:"विशेषताएं", nav_how:"यह कैसे काम करता है", nav_login:"लॉगिन", nav_start:"शुरू करें", hero_badge:"#1 वर्कर प्लेटफॉर्म", hero_h1a:"जुड़ें। काम करें।", hero_h1b:"सफल हों।", hero_p:"कुशल श्रमिकों को प्रबंधकों से जोड़ने वाला आधुनिक मंच। नौकरियां पोस्ट करें, प्रतिभा को नियुक्त करें और अपना करियर बढ़ाएं।", hero_start:"शुरू करें", hero_login:"लॉगिन", stat_workers:"श्रमिक", stat_managers:"प्रबंधक", stat_jobs:"नौकरियां", cat_construction:"निर्माण", cat_plumbing:"प्लंबिंग", cat_electrician:"इलेक्ट्रीशियन", cat_painting:"पेंटिंग", feat_label:"हमारी खासियत", feat_h2:"WorkConnect क्यों चुनें?", feat_sub:"उन श्रमिकों के लिए जो अपने काम पर गर्व करते हैं", feat1_t:"तत्काल कनेक्शन", feat1_d:"नियोक्ताओं और श्रमिकों से सीधे जुड़ें।", feat2_t:"विश्वसनीय और सुरक्षित", feat2_d:"सत्यापित प्रोफाइल, सुरक्षित मैसेजिंग और पूर्ण गोपनीयता।", feat3_t:"सीधा संदेश", feat3_d:"श्रमिकों और प्रबंधकों के बीच दो-तरफा चैट।", feat4_t:"प्रगति ट्रैक करें", feat4_d:"आवेदनों और भर्ती की वास्तविक समय में निगरानी करें।", how_label:"सरल कदम", how_h2:"यह कैसे काम करता है", how_sub:"2 मिनट में शुरू करें", step1_t:"पंजीकरण", step1_d:"वर्कर या मैनेजर के रूप में साइन अप करें", step2_t:"प्रोफाइल पूरा करें", step2_d:"अपने कौशल और प्राथमिकताएं जोड़ें", step3_t:"जुड़ें", step3_d:"नौकरियां खोजें या अवसर पोस्ट करें", step4_t:"नियुक्ति पाएं", step4_d:"साथ काम करना शुरू करें", login_h:"वापस स्वागत है", login_sub:"जारी रखने के लिए लॉगिन करें", lbl_email:"ईमेल", lbl_email_phone:"ईमेल या फोन नंबर", lbl_password:"पासवर्ड", forgot:"पासवर्ड भूल गए?", btn_login:"लॉगिन", no_acc:"खाता नहीं है?", btn_register:"पंजीकरण", signup_h:"खाता बनाएं", signup_sub:"जारी रखने के लिए अपनी भूमिका चुनें", role_worker:"वर्कर", role_manager:"मैनेजर", have_acc:"पहले से खाता है?", btn_login_link:"लॉगिन", wr_h:"वर्कर साइन अप", wr_sub:"अपने कौशल से मेल खाने वाली नौकरियां खोजें", mr_h:"मैनेजर साइन अप", mr_sub:"नौकरियां पोस्ट करें और कुशल श्रमिकों को नियुक्त करें", lbl_fullname:"पूरा नाम *", lbl_mobile:"मोबाइल नंबर *", lbl_jobrole:"नौकरी की भूमिका *", lbl_worktype:"कार्य प्रकार *", lbl_experience:"अनुभव *", lbl_state:"राज्य *", lbl_district:"जिला *", lbl_city:"शहर *", lbl_timing:"कार्य समय *", lbl_education:"शिक्षा (वैकल्पिक)", lbl_workers_needed:"आवश्यक श्रमिक *", wt_full:"पूर्णकालिक", wt_part:"अंशकालिक", wt_contract:"अनुबंध", wt_daily:"दैनिक मजदूरी", exp_fresher:"नौसिखिया", btn_create:"खाता बनाएं", forgot_h:"पासवर्ड रीसेट", forgot_sub:"OTP प्राप्त करने के लिए अपना पंजीकृत ईमेल दर्ज करें", btn_send_otp:"OTP भेजें", lbl_otp:"6-अंकीय OTP दर्ज करें", lbl_newpass:"नया पासवर्ड", btn_reset:"पासवर्ड रीसेट", back_login:"लॉगिन पर वापस जाएं", welcome_prefix:"स्वागत है,", menu_dashboard:"डैशबोर्ड", menu_find_jobs:"नौकरियां खोजें", menu_applications:"आवेदन", menu_saved:"सहेजी गई नौकरियां", menu_offers:"नौकरी ऑफर", menu_messages:"संदेश", menu_skill_test:"कौशल परीक्षा", menu_wage_estimator:"मजदूरी अनुमानक", menu_referrals:"रेफरल", menu_account:"खाता", menu_logout:"लॉगआउट", menu_post_job:"नौकरी पोस्ट करें", menu_my_jobs:"मेरी नौकरी पोस्ट", menu_client_requests:"क्लाइंट अनुरोध", menu_accepted_workers:"स्वीकृत श्रमिक", stat_available:"उपलब्ध नौकरियां", stat_applied:"आवेदित", stat_pending:"लंबित", stat_accepted:"स्वीकृत", stat_rejected:"अस्वीकृत", stat_saved:"सहेजी गई नौकरियां", stat_active_jobs:"सक्रिय नौकरियां", stat_pending_review:"समीक्षा लंबित", rec_jobs_ai:"अनुशंसित नौकरियां (AI मैच)", view_all:"सभी देखें", recent_activity:"हाल की गतिविधि", trust_score:"विश्वास स्कोर", profile_completion:"प्रोफाइल पूर्णता", complete_profile:"प्रोफाइल पूरा करें", smart_matches:"स्मार्ट मैच", notifications:"सूचनाएं", btn_search:"खोजें", btn_browse_all:"सभी देखें", my_applications:"मेरे आवेदन", conversations:"बातचीत", select_conversation:"बातचीत चुनें", select_contact_msg:"संदेश भेजने के लिए संपर्क चुनें", skill_cert_test:"कौशल प्रमाणन परीक्षा", daily_wage_est:"दैनिक मजदूरी अनुमानक", wage_sub:"नौकरी की भूमिका और शहर के आधार पर दैनिक मजदूरी का अनुमान लगाएं।", wage_sub_mgr:"नई भर्ती के बजट के लिए बाजार मजदूरी का अनुमान लगाएं।", lbl_jobrole_plain:"नौकरी की भूमिका", lbl_city_plain:"शहर", btn_estimate_wage:"मजदूरी अनुमान लगाएं", wage_range_lbl:"अनुमानित दैनिक मजदूरी", referral_program:"रेफरल प्रोग्राम", your_ref_code:"आपका रेफरल कोड", ref_sub:"अपने दोस्तों के साथ कोड साझा करें। उपयोग करने पर 50 अंक पाएं!", total_ref_points:"कुल रेफरल अंक", have_ref_code:"क्या आपके पास रेफरल कोड है?", btn_apply:"लागू करें", account_settings:"खाता सेटिंग्स", lbl_fullname_plain:"पूरा नाम", lbl_mobile_plain:"मोबाइल नंबर", lbl_jobroles_csv:"नौकरी की भूमिकाएं (कॉमा से अलग)", lbl_worktype_plain:"कार्य प्रकार", lbl_experience_plain:"अनुभव", lbl_state_plain:"राज्य", lbl_district_plain:"जिला", lbl_education_plain:"शिक्षा", save_profile:"प्रोफाइल सहेजें", switch_to_manager:"मैनेजर पर स्विच करें", switch_to_worker:"वर्कर पर स्विच करें", post_new_job:"नई नौकरी पोस्ट करें", post_new_job_short:"नई नौकरी पोस्ट", lbl_job_title:"नौकरी का शीर्षक *", lbl_exp_needed:"आवश्यक अनुभव *", post_job:"नौकरी पोस्ट करें" }
};

let currentLang = localStorage.getItem('wc_lang') || 'en';

function applyLanguage(lang) {
  currentLang = lang;
  localStorage.setItem('wc_lang', lang);
  const dict = I18N[lang] || I18N.en;
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.textContent = dict[key];
  });
  const label = document.getElementById('currentLangLabel');
  if (label) label.textContent = lang === 'en' ? 'EN' : lang === 'te' ? 'తె' : 'हि';
  document.documentElement.lang = lang;
  document.body.classList.remove('lang-te', 'lang-hi');
  if (lang === 'te') document.body.classList.add('lang-te');
  if (lang === 'hi') document.body.classList.add('lang-hi');
}

function setLanguage(lang) {
  applyLanguage(lang);
  document.getElementById('langMenu')?.classList.remove('open');
  apiRequest('POST', '/prefs', { lang }).catch(() => {});
}

function toggleLangMenu(e) {
  e.stopPropagation();
  document.getElementById('langMenu')?.classList.toggle('open');
}

document.addEventListener('click', () => {
  document.getElementById('langMenu')?.classList.remove('open');
  document.querySelectorAll('.notif-popover').forEach(p => p.classList.remove('open'));
});

// ---------- LOCATIONS & ROLES ----------
const LOCATIONS = {
  "Andhra Pradesh": { "Visakhapatnam": ["Visakhapatnam","Vizianagaram","Anakapalle","Bheemunipatnam"], "Guntur": ["Guntur","Tenali","Mangalagiri","Ponnur"], "Krishna": ["Vijayawada","Machilipatnam","Gudivada","Nuzvid"], "Chittoor": ["Tirupati","Chittoor","Madanapalle","Punganur"] },
  "Telangana": { "Hyderabad": ["Hyderabad","Secunderabad","Gachibowli","Madhapur"], "Warangal": ["Warangal","Hanamkonda","Kazipet"], "Karimnagar": ["Karimnagar","Ramagundam","Jagtial"], "Nizamabad": ["Nizamabad","Bodhan","Kamareddy"] },
  "Tamil Nadu": { "Chennai": ["T Nagar","Anna Nagar","Adyar","Velachery","Tambaram"], "Coimbatore": ["Coimbatore","Pollachi","Mettupalayam"], "Madurai": ["Madurai","Melur","Usilampatti"], "Salem": ["Salem","Attur","Mettur"] },
  "Karnataka": { "Bangalore": ["Whitefield","Koramangala","Indiranagar","Electronic City"], "Mysore": ["Mysore","Nanjangud","Hunsur"], "Hubli": ["Hubli","Dharwad","Gadag"], "Mangalore": ["Mangalore","Udupi","Puttur"] },
  "Maharashtra": { "Mumbai": ["Andheri","Bandra","Dadar","Thane","Navi Mumbai"], "Pune": ["Pune","Pimpri","Chinchwad","Hinjewadi"], "Nagpur": ["Nagpur","Kamptee","Katol"], "Nashik": ["Nashik","Malegaon","Sinnar"] },
  "Delhi": { "New Delhi": ["Karol Bagh","Connaught Place","Dwarka","Rohini","Saket"], "South Delhi": ["Saket","Hauz Khas","Greater Kailash"], "North Delhi": ["Model Town","Civil Lines","Kamla Nagar"], "East Delhi": ["Laxmi Nagar","Mayur Vihar","Preet Vihar"] }
};
const JOB_ROLES = ["Electrician","Plumber","Carpenter","Painter","Mason","Welder","Driver","Security Guard","Cleaner","Gardener","Cook","Helper","Mechanic","AC Technician","Tailor"];

// ---------- LOADING SCREEN ----------
function initLoading() {
  const bar = document.getElementById('loadBar');
  let pct = 0;
  const int = setInterval(() => {
    pct += Math.random() * 18 + 6;
    if (pct >= 100) {
      pct = 100;
      clearInterval(int);
      setTimeout(() => {
        document.getElementById('loadingScreen')?.classList.add('fade-out');
        const landing = document.getElementById('landingPage');
        if (landing) { landing.style.transition = 'opacity 0.8s ease'; landing.style.opacity = '1'; }
        setTimeout(() => document.getElementById('loadingScreen')?.remove(), 900);
      }, 400);
    }
    if (bar) bar.style.width = Math.min(pct, 100) + '%';
  }, 180);
}

// ---------- TOAST ----------
function toast(msg, type = 'info') {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent = msg;
  t.className = 'toast ' + type;
  setTimeout(() => t.classList.add('hidden'), 3200);
}

// ---------- AUTH ----------
let selectedProf = '';
function showAuth(tab) {
  document.getElementById('landingPage').style.display = 'none';
  document.getElementById('authModal').classList.remove('hidden');
  ['loginForm','professionForm','workerRegisterForm','managerRegisterForm','forgotForm'].forEach(id => {
    const el = document.getElementById(id); if (el) el.classList.add('hidden');
  });
  const map = { login: 'loginForm', register: 'professionForm', forgot: 'forgotForm' };
  document.getElementById(map[tab] || 'loginForm').classList.remove('hidden');
  if (tab === 'forgot') resetForgotFlow();
}

function closeAuth() {
  document.getElementById('authModal').classList.add('hidden');
  document.getElementById('landingPage').style.display = 'block';
}

function showForgot(e) { e.preventDefault(); showAuth('forgot'); }

function selectProfession(p) {
  selectedProf = p;
  ['loginForm','professionForm','workerRegisterForm','managerRegisterForm','forgotForm'].forEach(id => {
    const el = document.getElementById(id); if (el) el.classList.add('hidden');
  });
  if (p === 'worker') {
    document.getElementById('workerRegisterForm').classList.remove('hidden');
    populateWorkerForm();
  } else {
    document.getElementById('managerRegisterForm').classList.remove('hidden');
    populateManagerForm();
  }
}

function fillSelect(el, options, placeholder = '-- Select --') {
  if (!el) return;
  el.innerHTML = `<option value="">${placeholder}</option>` + options.map(o => `<option value="${escapeHtml(o)}">${escapeHtml(o)}</option>`).join('');
}

function populateWorkerForm() {
  fillSelect(document.getElementById('w_jobRole'), JOB_ROLES);
  fillSelect(document.getElementById('w_state'), Object.keys(LOCATIONS));
  fillSelect(document.getElementById('w_district'), []);
}

function populateManagerForm() {
  fillSelect(document.getElementById('m_state'), Object.keys(LOCATIONS));
  fillSelect(document.getElementById('m_district'), []);
  fillSelect(document.getElementById('m_city'), []);
}

function updateDistricts(prefix) {
  const state = document.getElementById(prefix + '_state').value;
  fillSelect(document.getElementById(prefix + '_district'), state ? Object.keys(LOCATIONS[state] || {}) : []);
  fillSelect(document.getElementById(prefix + '_city'), []);
}

function updateCities(prefix) {
  const state = document.getElementById(prefix + '_state').value;
  const district = document.getElementById(prefix + '_district').value;
  fillSelect(document.getElementById(prefix + '_city'), (state && district && LOCATIONS[state]?.[district]) || []);
}

async function registerWorker() {
  const name = document.getElementById('w_name').value.trim();
  const mobile = document.getElementById('w_mobile').value.trim();
  const email = document.getElementById('w_email').value.trim();
  const password = document.getElementById('w_password').value;
  const jobRole = document.getElementById('w_jobRole').value;
  const workType = document.getElementById('w_workType').value;
  const experience = document.getElementById('w_experience').value;
  const state = document.getElementById('w_state').value;
  const district = document.getElementById('w_district').value;
  const timing = document.getElementById('w_timing').value;

  if (!name || !mobile || !email || !password || !jobRole || !workType || !experience || !state || !district || !timing) {
    return toast('Please fill all required fields', 'error');
  }
  if (password.length < 4) return toast('Password must be at least 4 characters', 'error');

  try {
    const res = await apiRequest('POST', '/auth/register', {
      profession: 'worker', name, mobile, email, password, jobRole, workType, experience, state, district, timing
    });
    localStorage.removeItem('wc_currentUser');
    await updateLandingStats();
    toast(res.message || 'Account created! Please login to continue.', 'success');
    setTimeout(() => {
      ['w_name','w_mobile','w_email','w_password'].forEach(id => { const el = document.getElementById(id); if (el) el.value = ''; });
      const le = document.getElementById('loginEmail'); if (le) le.value = email;
      const lp = document.getElementById('loginPassword'); if (lp) lp.value = '';
      showAuth('login');
    }, 600);
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function registerManager() {
  const name = document.getElementById('m_name').value.trim();
  const mobile = document.getElementById('m_mobile').value.trim();
  const email = document.getElementById('m_email').value.trim();
  const password = document.getElementById('m_password').value;
  const state = document.getElementById('m_state').value;
  const district = document.getElementById('m_district').value;
  const city = document.getElementById('m_city').value;

  if (!name || !mobile || !email || !password || !state || !district || !city) {
    return toast('Please fill all required fields', 'error');
  }
  if (password.length < 4) return toast('Password must be at least 4 characters', 'error');

  try {
    const res = await apiRequest('POST', '/auth/register', {
      profession: 'manager', name, mobile, email, password, state, district, city
    });
    localStorage.removeItem('wc_currentUser');
    await updateLandingStats();
    toast(res.message || 'Account created! Please login to continue.', 'success');
    setTimeout(() => {
      ['m_name','m_mobile','m_email','m_password'].forEach(id => { const el = document.getElementById(id); if (el) el.value = ''; });
      const le = document.getElementById('loginEmail'); if (le) le.value = email;
      const lp = document.getElementById('loginPassword'); if (lp) lp.value = '';
      showAuth('login');
    }, 600);
  } catch (err) {
    toast(err.message, 'error');
  }
}

function togglePassword(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  const icon = btn?.querySelector('i');
  if (icon) {
    icon.classList.toggle('fa-eye', !show);
    icon.classList.toggle('fa-eye-slash', show);
  }
}

async function handleLogin() {
  const identifier = document.getElementById('loginEmail').value.trim();
  const password = document.getElementById('loginPassword').value;
  if (!identifier || !password) return toast('Enter email/phone and password', 'error');

  try {
    const res = await apiRequest('POST', '/auth/login', { identifier, password });
    localStorage.setItem('wc_currentUser', JSON.stringify(res.user));
    toast('Login successful!', 'success');
    setTimeout(() => redirectDashboard(res.user), 350);
  } catch (err) {
    toast(err.message, 'error');
  }
}

let forgotOtpState = null;

function resetForgotFlow() {
  forgotOtpState = null;
  document.getElementById('forgotStep1')?.classList.remove('hidden');
  document.getElementById('forgotStep2')?.classList.add('hidden');
  ['forgotEmail', 'forgotOtp', 'forgotNewPass'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
}

async function sendForgotOtp() {
  const emailInput = document.getElementById('forgotEmail');
  const email = (forgotOtpState?.email || emailInput?.value || '').trim();
  if (!email) return toast('Enter your email', 'error');

  try {
    const res = await apiRequest('POST', '/auth/forgot/send-otp', { email });
    forgotOtpState = { email: res.email };
    document.getElementById('forgotStep1')?.classList.add('hidden');
    document.getElementById('forgotStep2')?.classList.remove('hidden');

    const notice = document.getElementById('forgotOtpNotice');
    if (notice) {
      notice.innerHTML = '';
      const line1 = document.createElement('div');
      line1.textContent = `OTP sent to ${res.email}`;
      line1.style.fontWeight = '600';
      const line2 = document.createElement('div');
      line2.style.marginTop = '4px';
      line2.style.color = 'var(--text-muted)';
      line2.innerHTML = `Demo Email Inbox OTP: <strong style="color:var(--worker-secondary);letter-spacing:2px;">${escapeHtml(res.demoOtp)}</strong> (valid for 5 min)`;
      notice.append(line1, line2);
    }
    const otpEl = document.getElementById('forgotOtp');
    if (otpEl) { otpEl.value = ''; otpEl.focus(); }
    toast(res.message || `OTP sent to ${res.email}`, 'success');
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function handleForgot() {
  if (!forgotOtpState) return toast('Please request an OTP first', 'error');
  const otp = document.getElementById('forgotOtp')?.value.trim();
  const newPassword = document.getElementById('forgotNewPass')?.value || '';
  if (!otp || !newPassword) return toast('Enter OTP and new password', 'error');
  if (newPassword.length < 4) return toast('Password must be at least 4 characters', 'error');

  try {
    const res = await apiRequest('POST', '/auth/forgot/reset', {
      email: forgotOtpState.email, otp, newPassword
    });
    forgotOtpState = null;
    toast(res.message || 'Password reset successful!', 'success');
    setTimeout(() => showAuth('login'), 800);
  } catch (err) {
    toast(err.message, 'error');
  }
}

function redirectDashboard(user) {
  window.location.href = user.profession === 'worker' ? 'worker-dashboard.html' : 'manager-dashboard.html';
}
function logout() {
  localStorage.removeItem('wc_currentUser');
  window.location.href = 'index.html';
}
function getCurrentUser() {
  if (STATE.user) return STATE.user;
  const u = localStorage.getItem('wc_currentUser');
  if (!u) { window.location.href = 'index.html'; return null; }
  try {
    const parsed = JSON.parse(u);
    STATE.user = parsed;
    return parsed;
  } catch {
    window.location.href = 'index.html';
    return null;
  }
}
function setCurrentUser(user) {
  STATE.user = user;
  localStorage.setItem('wc_currentUser', JSON.stringify(user));
}

function timeAgo(ts) {
  const d = Date.now() - ts;
  if (d < 60000) return 'just now';
  if (d < 3600000) return Math.floor(d / 60000) + 'm ago';
  if (d < 86400000) return Math.floor(d / 3600000) + 'h ago';
  return Math.floor(d / 86400000) + 'd ago';
}
function toggleSidebar() { document.querySelector('.sidebar')?.classList.toggle('open'); }
function setText(id, val) { const el = document.getElementById(id); if (el) el.textContent = val; }
function renderTo(ids, html) { ids.forEach(id => { const el = document.getElementById(id); if (el) el.innerHTML = html; }); }

// ============================================
// FEATURE 1 & 2: MATCH SCORE & TRUST BADGE HELPERS
// ============================================
function calculateMatchScore(worker, job) {
  if (typeof job.matchScore === 'number') return job.matchScore;
  let score = 0;
  const workerRoles = (worker.jobRoles || []).map(r => r.toLowerCase());
  const jobRole = (job.role || '').toLowerCase();
  if (workerRoles.includes(jobRole)) score += 40;
  else if (workerRoles.some(r => jobRole.includes(r) || r.includes(jobRole))) score += 20;
  const workerCity = (worker.city || '').toLowerCase();
  const workerDistrict = (worker.district || '').toLowerCase();
  const jobCity = (job.city || '').toLowerCase();
  const jobDistrict = (job.district || '').toLowerCase();
  if (workerCity && workerCity === jobCity) score += 30;
  else if (workerDistrict && workerDistrict === jobDistrict) score += 20;
  else if (worker.state && worker.state === job.state) score += 10;
  const expLevels = { 'Fresher': 0, '1-2 Years': 1, '3-5 Years': 2, '5+ Years': 3 };
  const workerExp = expLevels[worker.experience] || 0;
  const jobExp = expLevels[job.experience] || 0;
  if (workerExp >= jobExp) score += 20;
  else if (workerExp === jobExp - 1) score += 10;
  if (worker.workType && worker.workType === job.workType) score += 10;
  return Math.min(score, 100);
}
function getMatchBadgeClass(score) { return score >= 80 ? 'high' : score >= 50 ? 'medium' : 'low'; }
function getMatchBadgeIcon(score) { return score >= 80 ? 'fa-star' : score >= 50 ? 'fa-check-circle' : 'fa-circle'; }

function getTrustBadge(score) {
  if (score >= 80) return { label: 'Highly Trusted', color: 'high', icon: 'fa-shield-alt' };
  if (score >= 50) return { label: 'Trusted', color: 'medium', icon: 'fa-shield' };
  return { label: 'New Member', color: 'low', icon: 'fa-user' };
}

// ============================================
// FEATURE 3: SKILL TEST / CERTIFICATION
// ============================================
const SKILL_QUESTIONS = {
  Electrician: [
    { q: 'What is the standard voltage in Indian homes?', options: ['110V', '220V', '440V', '12V'], answer: 1 },
    { q: 'Which wire is used for earthing?', options: ['Red', 'Black', 'Green', 'Blue'], answer: 2 },
    { q: 'What does MCB stand for?', options: ['Main Circuit Breaker', 'Miniature Circuit Breaker', 'Motor Control Box', 'Main Control Board'], answer: 1 },
    { q: 'Which tool is used to test voltage?', options: ['Hammer', 'Multimeter', 'Screwdriver', 'Pliers'], answer: 1 },
    { q: 'What is the unit of electrical resistance?', options: ['Volt', 'Ampere', 'Ohm', 'Watt'], answer: 2 }
  ],
  Plumber: [
    { q: 'Which pipe is commonly used for water supply?', options: ['PVC', 'Copper', 'Steel', 'All of these'], answer: 3 },
    { q: 'What is a P-trap used for?', options: ['Increase pressure', 'Prevent sewer gas', 'Filter water', 'Heat water'], answer: 1 },
    { q: 'Which tool is used to cut pipes?', options: ['Saw', 'Pipe cutter', 'Hammer', 'Drill'], answer: 1 },
    { q: 'What causes a leaky faucet?', options: ['Worn washer', 'Clogged drain', 'Low pressure', 'Dirty water'], answer: 0 },
    { q: 'What is the standard water pressure in homes?', options: ['10-20 PSI', '40-60 PSI', '100-120 PSI', '200 PSI'], answer: 1 }
  ],
  Carpenter: [
    { q: 'Which wood is best for furniture?', options: ['Pine', 'Teak', 'Bamboo', 'Plywood'], answer: 1 },
    { q: 'What is a dovetail joint used for?', options: ['Decorative', 'Strong corner joint', 'Hinge', 'Handle'], answer: 1 },
    { q: 'Which tool measures angles?', options: ['Ruler', 'Protractor', 'Hammer', 'Chisel'], answer: 1 },
    { q: 'What is sanding used for?', options: ['Cutting', 'Smoothing', 'Joining', 'Painting'], answer: 1 },
    { q: 'Which is a type of wood finish?', options: ['Varnish', 'Cement', 'Paint thinner', 'Glue'], answer: 0 }
  ]
};

function renderSkillTest(role) {
  const activeRole = SKILL_QUESTIONS[role] ? role : 'Electrician';
  const questions = SKILL_QUESTIONS[activeRole];
  const roleButtons = Object.keys(SKILL_QUESTIONS).map(r =>
    `<button type="button" class="btn-sm ${r === activeRole ? 'primary' : 'ghost'}" onclick="loadSkillTestSection('${r}')">${r}</button>`
  ).join(' ');
  let html = `<div class="skill-test-container">`;
  html += `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px;">${roleButtons}</div>`;
  html += `<h3>${activeRole} Skill Test</h3><p class="sub">Answer 5 questions (need 4/5) to earn your verified badge.</p>`;
  questions.forEach((q, i) => {
    html += `<div class="skill-question"><h4>${i + 1}. ${escapeHtml(q.q)}</h4><div class="skill-options">`;
    q.options.forEach((opt, j) => {
      html += `<label class="skill-option"><input type="radio" name="q${i}" value="${j}"> ${escapeHtml(opt)}</label>`;
    });
    html += `</div></div>`;
  });
  html += `<button class="btn-primary full" onclick="submitSkillTest('${activeRole}')"><i class="fas fa-check"></i> Submit Test</button></div>`;
  return html;
}

async function submitSkillTest(role) {
  const user = getCurrentUser(); if (!user) return;
  const questions = SKILL_QUESTIONS[role] || SKILL_QUESTIONS.Electrician;
  const answers = questions.map((_, i) => {
    const selected = document.querySelector(`input[name="q${i}"]:checked`);
    return selected ? parseInt(selected.value, 10) : null;
  });

  try {
    const res = await apiRequest('POST', '/skill-test/submit', { email: user.email, role, answers });
    if (res.user) setCurrentUser(res.user);
    toast(res.message, res.passed ? 'success' : 'error');
    if (res.passed) {
      renderTrustScore();
      loadWorkerProfile();
    }
  } catch (err) {
    toast(err.message, 'error');
  }
}

// ============================================
// FEATURE 4: WAGE ESTIMATOR
// ============================================
const WAGE_DATA = {
  Electrician: { min: 800, max: 1500 }, Plumber: { min: 700, max: 1300 },
  Carpenter: { min: 900, max: 1600 }, Painter: { min: 600, max: 1100 },
  Mason: { min: 800, max: 1400 }, Welder: { min: 1000, max: 1800 },
  Driver: { min: 500, max: 1000 }, 'Security Guard': { min: 400, max: 800 },
  Cleaner: { min: 300, max: 600 }, Gardener: { min: 400, max: 700 },
  Cook: { min: 500, max: 1200 }, Helper: { min: 300, max: 600 },
  Mechanic: { min: 700, max: 1400 }, 'AC Technician': { min: 800, max: 1600 }, Tailor: { min: 500, max: 1000 }
};
const CITY_MULTIPLIER = { Chennai: 1.1, Mumbai: 1.3, Bangalore: 1.2, Delhi: 1.2, Hyderabad: 1.1, Pune: 1.15 };

function calculateWage(role, city) {
  const base = WAGE_DATA[role] || { min: 500, max: 1000 };
  const mult = CITY_MULTIPLIER[city] || 1.0;
  return { min: Math.round(base.min * mult), max: Math.round(base.max * mult) };
}

// ============================================
// FEATURE 5: REFERRAL SYSTEM
// ============================================
async function applyReferral(code) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/referrals/apply', { email: user.email, code });
    if (res.user) setCurrentUser(res.user);
    toast(res.message || 'Referral applied! You got 10 points', 'success');
    loadReferralInfo();
  } catch (err) {
    toast(err.message, 'error');
  }
}

// ============================================
// FEATURE 6: QUICK APPLY + SMART NOTIFICATIONS
// ============================================
async function sendQuickApply(jobId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/applications', { jobId, workerEmail: user.email, quick: true });
    toast(res.message || 'Quick applied!', 'success');
    await syncWorkerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function renderSmartNotifications() {
  const c = document.getElementById('smartNotifList'); if (!c) return;
  const matches = STATE.smartMatches || [];
  c.innerHTML = matches.length === 0
    ? `<p class="empty-state" style="padding:20px;">No new matching jobs</p>`
    : matches.slice(0, 3).map(j => `
      <div class="list-item">
        <div class="item-icon"><i class="fas fa-star"></i></div>
        <div class="item-info"><h4>${escapeHtml(j.title)}</h4><p>${j.matchScore ?? 0}% match · ${escapeHtml(j.city)}</p></div>
        <button class="btn-sm primary" onclick="sendQuickApply(${j.id})">Quick Apply</button>
      </div>`).join('');
}

// ---------- WORKER DASHBOARD ----------
async function syncWorkerDashboard(query = '') {
  const user = getCurrentUser(); if (!user) return;
  try {
    const qParam = query ? `&q=${encodeURIComponent(query)}` : '';
    const data = await apiRequest('GET', `/dashboard/worker?email=${encodeURIComponent(user.email)}${qParam}`);
    setCurrentUser(data.user);
    STATE.stats = data.stats;
    STATE.jobs = data.jobs || [];
    STATE.smartMatches = data.smartMatches || [];
    STATE.applications = data.applications || [];
    STATE.savedJobIds = data.savedJobIds || [];
    STATE.savedJobs = data.savedJobs || [];
    STATE.offers = data.offers || [];
    STATE.messages = data.messages || [];
    STATE.notifications = data.notifications || [];

    document.getElementById('workerName').textContent = data.user.name.split(' ')[0];
    document.getElementById('workerAvatar').textContent = data.user.name.charAt(0).toUpperCase();
    refreshWorkerStats();
    renderWorkerJobs();
    loadWorkerApplications();
    loadSavedJobs();
    loadOffers();
    loadWorkerMessages();
    loadWorkerActivities();
    loadWorkerNotifications();
    updateProfileCompletion();
    renderSmartNotifications();
    renderTrustScore();
    loadReferralInfo();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function initWorkerDashboard() {
  const user = getCurrentUser(); if (!user) return;
  if (user.profession !== 'worker') { redirectDashboard(user); return; }
  populateWageSelectors();
  await syncWorkerDashboard();
  loadWorkerProfile();
}

function refreshWorkerStats() {
  const s = STATE.stats || {};
  setText('statAvailable', s.available ?? 0);
  setText('statApplied', s.applied ?? 0);
  setText('statPending', s.pending ?? 0);
  setText('statAccepted', s.accepted ?? 0);
  setText('statRejected', s.rejected ?? 0);
  setText('statSaved', s.saved ?? 0);
}

function renderTrustScore() {
  const user = getCurrentUser(); if (!user) return;
  const score = user.trustScore ?? 0;
  const badge = getTrustBadge(score);
  const el = document.getElementById('trustScoreDisplay'); if (!el) return;
  el.innerHTML = `<div class="trust-score-card"><div class="trust-score-value ${badge.color}">${score}<span>/100</span></div><div class="trust-score-label"><i class="fas ${badge.icon}"></i> ${badge.label}</div>${user.skillTestPassed?.length ? `<div class="verified-badges">${user.skillTestPassed.map(r => `<span class="verified-badge"><i class="fas fa-check-circle"></i> Verified ${escapeHtml(r)}</span>`).join('')}</div>` : ''}</div>`;
}

function renderWorkerJobs(filter = '') {
  const user = getCurrentUser(); if (!user) return;
  const f = (filter === '__all__' ? '' : (filter || '')).trim().toLowerCase();
  const filtered = (STATE.jobs || []).filter(j => {
    if (!f) return true;
    return (j.title || '').toLowerCase().includes(f) ||
           (j.role || '').toLowerCase().includes(f) ||
           (j.city || '').toLowerCase().includes(f) ||
           (j.district || '').toLowerCase().includes(f) ||
           (j.state || '').toLowerCase().includes(f) ||
           (j.manager || '').toLowerCase().includes(f);
  });

  const html = filtered.length === 0
    ? `<div class="empty-state"><i class="fas fa-briefcase"></i><p>${f ? 'No jobs match your search.' : 'No jobs posted by managers yet.'}</p>${f ? `<br><button class="btn-sm ghost" onclick="document.getElementById('jobSearch') && (document.getElementById('jobSearch').value=''); loadWorkerJobs('')">Show All Jobs</button>` : ''}</div>`
    : filtered.map(j => {
        const score = calculateMatchScore(user, j);
        const badgeClass = getMatchBadgeClass(score);
        const badgeIcon = getMatchBadgeIcon(score);
        const safeMgrEmail = (j.managerEmail || '').replace(/'/g, "\\'");
        const safeMgrName = (j.manager || '').replace(/'/g, "\\'");
        return `
      <div class="job-card" onclick="viewJobDetails(${j.id})">
        <div class="job-header">
          <div><h4>${escapeHtml(j.title)}</h4><p class="company"><i class="fas fa-user-tie"></i> ${escapeHtml(j.manager)} · <i class="fas fa-map-marker-alt"></i> ${escapeHtml(j.city)}</p></div>
          <div style="display:flex;flex-direction:column;gap:6px;align-items:flex-end;">
            <span class="status-badge pending">${escapeHtml(j.workType)}</span>
            <span class="match-badge ${badgeClass}"><i class="fas ${badgeIcon}"></i> ${score}% Match</span>
          </div>
        </div>
        <div class="job-tags">
          <span class="job-tag"><i class="fas fa-briefcase"></i> ${escapeHtml(j.role)}</span>
          <span class="job-tag"><i class="fas fa-clock"></i> ${escapeHtml(j.timing)}</span>
          <span class="job-tag"><i class="fas fa-users"></i> ${j.workers} workers</span>
          <span class="job-tag"><i class="fas fa-graduation-cap"></i> ${escapeHtml(j.education || 'Any')}</span>
        </div>
        <p style="font-size:13px;color:var(--text-muted);margin-bottom:10px;">Experience: ${escapeHtml(j.experience)} · Location: ${escapeHtml(j.district)}, ${escapeHtml(j.city)}</p>
        <div class="job-actions" onclick="event.stopPropagation()">
          <button class="btn-sm primary" onclick="applyJob(${j.id})"><i class="fas fa-paper-plane"></i> Apply</button>
          <button class="btn-sm ghost" onclick="saveJob(${j.id})"><i class="far fa-bookmark"></i> Save</button>
          <button class="btn-sm ghost" onclick="messageManager('${safeMgrEmail}','${safeMgrName}')"><i class="fas fa-comment"></i> Message</button>
        </div>
      </div>`;
      }).join('');
  renderTo(['jobList', 'jobListMain'], html);
}

function loadWorkerJobs(filter = '') {
  if (filter === '__all__') {
    const inp = document.getElementById('jobSearch');
    if (inp) inp.value = '';
    renderWorkerJobs('');
  } else {
    renderWorkerJobs(filter);
  }
}

function viewJobDetails(jobId) {
  const job = (STATE.jobs || []).find(j => j.id === jobId);
  if (!job) return;
  const user = getCurrentUser();
  const score = user ? calculateMatchScore(user, job) : 0;
  document.getElementById('jobModal')?.remove();
  const modalHTML = `
    <div id="jobModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='jobModal') closeJobDetails()">
      <div class="auth-card glass" style="max-width:550px; animation: slideIn 0.3s cubic-bezier(0.4,0,0.2,1);">
        <button class="close-btn" onclick="closeJobDetails()"><i class="fas fa-times"></i></button>
        <h2 style="margin-bottom:8px;">${escapeHtml(job.title)}</h2>
        <p class="sub" style="margin-bottom:20px;"><i class="fas fa-user-tie"></i> ${escapeHtml(job.manager)} · <i class="fas fa-map-marker-alt"></i> ${escapeHtml(job.city)}</p>
        <div style="margin-bottom:15px;"><span class="match-badge ${getMatchBadgeClass(score)}"><i class="fas ${getMatchBadgeIcon(score)}"></i> ${score}% Match</span></div>
        <div style="background:#fffaf5; border:1px solid var(--border); border-radius:12px; padding:15px; margin-bottom:20px;">
          <div class="job-detail-row"><span>Job Role</span><span>${escapeHtml(job.role)}</span></div>
          <div class="job-detail-row"><span>Work Type</span><span>${escapeHtml(job.workType)}</span></div>
          <div class="job-detail-row"><span>Workers Required</span><span>${job.workers}</span></div>
          <div class="job-detail-row"><span>Experience Needed</span><span>${escapeHtml(job.experience)}</span></div>
          <div class="job-detail-row"><span>Education</span><span>${escapeHtml(job.education || 'Any')}</span></div>
          <div class="job-detail-row"><span>Timings</span><span>${escapeHtml(job.timing)}</span></div>
          <div class="job-detail-row"><span>State & District</span><span>${escapeHtml(job.district)}, ${escapeHtml(job.state || job.location)}</span></div>
        </div>
        <div style="display:flex;gap:10px;margin-top:10px;">
          <button class="btn-primary full" onclick="applyJob(${job.id}); closeJobDetails();"><i class="fas fa-paper-plane"></i> Apply Now</button>
          <button class="btn-outline full" onclick="closeJobDetails()">Close</button>
        </div>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);
}
function closeJobDetails() { document.getElementById('jobModal')?.remove(); }

function viewMyWorkerProfile() {
  const user = getCurrentUser(); if (!user) return;
  const score = user.trustScore ?? 0;
  const badge = getTrustBadge(score);
  document.getElementById('viewProfileModal')?.remove();
  const modalHTML = `
    <div id="viewProfileModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='viewProfileModal') document.getElementById('viewProfileModal').remove()">
      <div class="auth-card glass" style="max-width:500px; animation: slideIn 0.3s cubic-bezier(0.4,0,0.2,1);">
        <button class="close-btn" onclick="document.getElementById('viewProfileModal').remove()"><i class="fas fa-times"></i></button>
        <div style="display:flex; align-items:center; gap:15px; margin-bottom:20px;">
          <div class="avatar" style="width:60px;height:60px;font-size:24px;">${escapeHtml(user.name.charAt(0).toUpperCase())}</div>
          <div><h2 style="font-size:22px;">${escapeHtml(user.name)} ${user.verified ? '<i class="fas fa-check-circle" style="color:var(--success);font-size:16px;"></i>' : ''}</h2><p style="color:var(--worker-primary);font-weight:600;">${escapeHtml(user.jobRoles?.[0] || 'Worker')}</p></div>
        </div>
        <div class="trust-score-card" style="margin-bottom:20px;"><div class="trust-score-value ${badge.color}">${score}<span>/100</span></div><div class="trust-score-label"><i class="fas ${badge.icon}"></i> ${badge.label}</div></div>
        <div style="background:#fffaf5; border:1px solid var(--border); border-radius:12px; padding:15px; margin-bottom:20px;">
          <div class="job-detail-row"><span>Mobile</span><span>${escapeHtml(user.mobile)}</span></div>
          <div class="job-detail-row"><span>Email</span><span>${escapeHtml(user.email)}</span></div>
          <div class="job-detail-row"><span>Work Type</span><span>${escapeHtml(user.workType)}</span></div>
          <div class="job-detail-row"><span>Experience</span><span>${escapeHtml(user.experience)}</span></div>
          <div class="job-detail-row"><span>Education</span><span>${escapeHtml(user.education || 'Not specified')}</span></div>
          <div class="job-detail-row"><span>Location</span><span>${escapeHtml(user.city || '-')}, ${escapeHtml(user.district || '-')}</span></div>
        </div>
        <button class="btn-primary full" onclick="document.getElementById('viewProfileModal').remove(); switchSection('account');">Edit Profile</button>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);
}

async function applyJob(jobId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/applications', { jobId, workerEmail: user.email, quick: false });
    toast(res.message || 'Successfully applied!', 'success');
    await syncWorkerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function saveJob(jobId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/saved-jobs/toggle', { jobId, workerEmail: user.email });
    toast(res.message, res.saved ? 'success' : 'info');
    await syncWorkerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadWorkerApplications() {
  const apps = STATE.applications || [];
  const c = document.getElementById('applicationsList'); if (!c) return;
  c.innerHTML = apps.length === 0
    ? `<div class="empty-state"><i class="fas fa-file-alt"></i><p>No applications yet</p></div>`
    : `<table class="data-table"><thead><tr><th>Job</th><th>Manager</th><th>Date</th><th>Status</th></tr></thead><tbody>
      ${apps.map(a => `<tr><td>${escapeHtml(a.jobTitle)} ${a.quick ? '<span class="match-badge high" style="font-size:9px;">Quick</span>' : ''}</td><td>${escapeHtml(a.managerName)}</td><td>${timeAgo(a.date)}</td><td><span class="status-badge ${a.status}">${a.status}</span></td></tr>`).join('')}
    </tbody></table>`;
}

function loadSavedJobs() {
  const saved = STATE.savedJobs || [];
  const c = document.getElementById('savedJobsList'); if (!c) return;
  c.innerHTML = saved.length === 0
    ? `<div class="empty-state"><i class="far fa-bookmark"></i><p>No saved jobs</p></div>`
    : saved.map(j => `<div class="job-card"><div class="job-header"><div><h4>${escapeHtml(j.title)}</h4><p class="company">${escapeHtml(j.manager)} · ${escapeHtml(j.city)}</p></div></div><div class="job-actions"><button class="btn-sm primary" onclick="applyJob(${j.id})">Apply</button><button class="btn-sm danger" onclick="saveJob(${j.id})">Remove</button></div></div>`).join('');
}

function loadOffers() {
  const offers = STATE.offers || [];
  const c = document.getElementById('offersList'); if (!c) return;
  c.innerHTML = offers.length === 0
    ? `<div class="empty-state"><i class="fas fa-gift"></i><p>No job offers yet</p></div>`
    : offers.map(o => `<div class="job-card"><div class="job-header"><div><h4>${escapeHtml(o.jobTitle)}</h4><p class="company">From ${escapeHtml(o.managerName)}</p></div><span class="status-badge ${o.status}">${o.status}</span></div>${o.status === 'pending' ? `<div class="job-actions"><button class="btn-sm success" onclick="respondOffer(${o.id},'accepted')">Accept</button><button class="btn-sm danger" onclick="respondOffer(${o.id},'rejected')">Reject</button></div>` : ''}</div>`).join('');
}

async function respondOffer(id, status) {
  try {
    const res = await apiRequest('PATCH', `/offers/${id}`, { status });
    toast(res.message || `Offer ${status}`, status === 'accepted' ? 'success' : 'info');
    await syncWorkerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadWorkerMessages() { loadMessages(); }

function loadWorkerActivities() {
  const apps = (STATE.applications || []).slice(0, 5);
  const c = document.getElementById('activitiesList'); if (!c) return;
  c.innerHTML = apps.length === 0
    ? `<p class="empty-state" style="padding:20px;">No recent activity</p>`
    : apps.map(a => `<div class="list-item"><div class="item-icon"><i class="fas fa-paper-plane"></i></div><div class="item-info"><h4>Applied for ${escapeHtml(a.jobTitle)}</h4><p>${escapeHtml(a.managerName)}</p></div><span class="item-time">${timeAgo(a.date)}</span></div>`).join('');
}

function loadWorkerNotifications() {
  const n = (STATE.notifications || []).slice(0, 5);
  const c = document.getElementById('notificationsList'); if (!c) return;
  c.innerHTML = n.length === 0
    ? `<p class="empty-state" style="padding:20px;">No notifications</p>`
    : n.map(x => `<div class="list-item"><div class="item-icon"><i class="fas fa-bell"></i></div><div class="item-info"><h4>${escapeHtml(x.text)}</h4></div><span class="item-time">${timeAgo(x.date)}</span></div>`).join('');
}

function updateProfileCompletion() {
  const user = getCurrentUser(); if (!user) return;
  const fields = ['name','mobile','email','workType','experience','state','district','city','timing'];
  const pct = Math.round((fields.filter(f => user[f]).length / fields.length) * 100);
  setText('profilePct', pct + '%');
  const bar = document.getElementById('profileBar'); if (bar) bar.style.width = pct + '%';
}

function loadWorkerProfile() {
  const user = getCurrentUser(); if (!user) return;
  ['name','mobile','email','workType','experience','state','district','city','education'].forEach(f => {
    const el = document.getElementById('acc_' + f); if (el) el.value = user[f] || '';
  });
  const r = document.getElementById('acc_jobRoles'); if (r) r.value = (user.jobRoles || []).join(', ');
  renderTrustScore();
  const st = document.getElementById('skillTestSection');
  if (st) st.innerHTML = renderSkillTest(user.jobRoles?.[0] || 'Electrician');
}

async function saveWorkerProfile() {
  const user = getCurrentUser(); if (!user) return;
  const payload = {};
  ['name','mobile','workType','experience','state','district','city','education'].forEach(f => {
    const el = document.getElementById('acc_' + f);
    if (el) payload[f] = el.value;
  });
  const r = document.getElementById('acc_jobRoles');
  if (r) payload.jobRoles = r.value.split(',').map(s => s.trim()).filter(Boolean);

  try {
    const res = await apiRequest('PUT', `/users/${encodeURIComponent(user.email)}`, payload);
    setCurrentUser(res.user);
    document.getElementById('workerName').textContent = res.user.name.split(' ')[0];
    document.getElementById('workerAvatar').textContent = res.user.name.charAt(0).toUpperCase();
    toast(res.message || 'Profile updated!', 'success');
    updateProfileCompletion();
    renderTrustScore();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function changeProfession() {
  const user = getCurrentUser(); if (!user) return;
  if (!confirm('Change profession? You will be logged out.')) return;
  const nextProf = user.profession === 'worker' ? 'manager' : 'worker';
  try {
    await apiRequest('PUT', `/users/${encodeURIComponent(user.email)}`, { profession: nextProf });
    toast('Profession changed. Please login again.', 'success');
    setTimeout(logout, 1200);
  } catch (err) {
    toast(err.message, 'error');
  }
}

// ---------- MESSAGES ----------
function loadMessages() {
  const user = getCurrentUser(); if (!user) return;
  const msgs = STATE.messages || [];
  const contacts = {};
  msgs.forEach(m => {
    const other = m.from.toLowerCase() === user.email.toLowerCase() ? m.to : m.from;
    const name = (m.from.toLowerCase() === user.email.toLowerCase() ? m.toName : m.fromName) || other;
    if (!contacts[other]) contacts[other] = { email: other, name, lastMsg: m.text, lastDate: m.date, unread: 0 };
    if (m.date >= contacts[other].lastDate) { contacts[other].lastMsg = m.text; contacts[other].lastDate = m.date; }
    if (m.to.toLowerCase() === user.email.toLowerCase() && !m.read) contacts[other].unread++;
  });
  const list = Object.values(contacts).sort((a, b) => b.lastDate - a.lastDate);
  const sidebar = document.getElementById('msgContacts'); if (!sidebar) return;
  sidebar.innerHTML = list.length === 0
    ? `<div class="empty-state" style="padding:30px 15px;"><i class="fas fa-comments"></i><p style="font-size:12px;">No messages</p></div>`
    : list.map(c => {
        const safeEmail = (c.email || '').replace(/'/g, "\\'");
        const safeName = (c.name || '').replace(/'/g, "\\'");
        return `<div class="msg-contact" onclick="openChat('${safeEmail}','${safeName}')"><h4>${escapeHtml(c.name)}${c.unread ? `<span style="background:var(--danger);color:#fff;font-size:10px;padding:2px 7px;border-radius:8px;">${c.unread}</span>` : ''}</h4><p>${escapeHtml(c.lastMsg)}</p></div>`;
      }).join('');
  if (activeChat) renderActiveChatThread();
}

let activeChat = null;
function renderActiveChatThread() {
  if (!activeChat) return;
  const user = getCurrentUser(); if (!user) return;
  const email = activeChat.email.toLowerCase();
  const me = user.email.toLowerCase();
  const msgs = (STATE.messages || [])
    .filter(m => (m.from.toLowerCase() === me && m.to.toLowerCase() === email) || (m.from.toLowerCase() === email && m.to.toLowerCase() === me))
    .sort((a, b) => a.date - b.date);
  const t = document.getElementById('chatThread');
  if (t) {
    t.innerHTML = msgs.length === 0
      ? `<div class="empty-state"><p>Start the conversation</p></div>`
      : msgs.map(m => `<div class="msg-bubble ${m.from.toLowerCase() === me ? 'sent' : 'received'}">${escapeHtml(m.text)}<span class="msg-time">${new Date(m.date).toLocaleString()}</span></div>`).join('');
    t.scrollTop = t.scrollHeight;
  }
}

async function openChat(email, name) {
  activeChat = { email, name };
  const h = document.getElementById('chatHeader'); if (h) h.textContent = name;
  renderActiveChatThread();
  const user = getCurrentUser();
  if (user) {
    try {
      await apiRequest('POST', '/messages/mark-read', { email: user.email, otherEmail: email });
      (STATE.messages || []).forEach(m => {
        if (m.from.toLowerCase() === email.toLowerCase() && m.to.toLowerCase() === user.email.toLowerCase()) m.read = true;
      });
    } catch { /* ignore */ }
  }
  const inp = document.getElementById('chatInput'); if (inp) inp.focus();
}

async function sendMessage() {
  if (!activeChat) return toast('Select a contact', 'error');
  const inp = document.getElementById('chatInput'); if (!inp) return;
  const text = inp.value.trim(); if (!text) return;
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/messages', {
      from: user.email, fromName: user.name, to: activeChat.email, toName: activeChat.name, text
    });
    inp.value = '';
    if (res.messageItem) STATE.messages.push(res.messageItem);
    renderActiveChatThread();
    loadMessages();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function messageManager(email, name) {
  const user = getCurrentUser(); if (!user) return;
  const exists = (STATE.messages || []).some(
    x => (x.from.toLowerCase() === user.email.toLowerCase() && x.to.toLowerCase() === email.toLowerCase()) ||
         (x.from.toLowerCase() === email.toLowerCase() && x.to.toLowerCase() === user.email.toLowerCase())
  );
  if (!exists) {
    try {
      const res = await apiRequest('POST', '/messages', {
        from: user.email, fromName: user.name, to: email, toName: name, text: '(Conversation started)'
      });
      if (res.messageItem) STATE.messages.push(res.messageItem);
    } catch (err) {
      return toast(err.message, 'error');
    }
  }
  toast('Opening chat...', 'info');
  setTimeout(() => { switchSection('messages'); openChat(email, name); }, 200);
}

// ---------- MANAGER ----------
async function syncManagerDashboard() {
  const user = getCurrentUser(); if (!user) return;
  try {
    const data = await apiRequest('GET', `/dashboard/manager?email=${encodeURIComponent(user.email)}`);
    setCurrentUser(data.user);
    STATE.stats = data.stats;
    STATE.jobs = data.jobs || [];
    STATE.applications = data.applications || [];
    STATE.offers = data.offers || [];
    STATE.messages = data.messages || [];
    STATE.notifications = data.notifications || [];

    document.getElementById('managerName').textContent = data.user.name.split(' ')[0];
    document.getElementById('managerAvatar').textContent = data.user.name.charAt(0).toUpperCase();
    refreshManagerStats();
    loadManagerJobs();
    loadManagerApplications();
    loadAcceptedWorkers();
    loadManagerMessages();
    loadManagerRecent();
    loadManagerNotifications();
    renderManagerNotifPopover();
    loadReferralInfo();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function initManagerDashboard() {
  const user = getCurrentUser(); if (!user) return;
  if (user.profession !== 'manager') { redirectDashboard(user); return; }
  populateManagerJobRoleSelect();
  populateWageSelectors();
  await syncManagerDashboard();
  loadManagerProfile();
}

function populateManagerJobRoleSelect() {
  const el = document.getElementById('jobRole');
  if (el && el.tagName === 'SELECT') fillSelect(el, JOB_ROLES, '-- Select Job Role --');
}

function refreshManagerStats() {
  const s = STATE.stats || {};
  setText('mStatJobs', s.activeJobs ?? 0);
  setText('mStatApplications', s.applications ?? 0);
  setText('mStatPending', s.pending ?? 0);
  setText('mStatAccepted', s.accepted ?? 0);
  setText('mStatRejected', s.rejected ?? 0);
}

async function postJob() {
  const user = getCurrentUser(); if (!user) return;
  const title = document.getElementById('jobTitle').value.trim();
  const role = document.getElementById('jobRole').value.trim();
  const workers = parseInt(document.getElementById('jobWorkers').value, 10);
  const city = document.getElementById('jobCity').value.trim();
  const district = document.getElementById('jobDistrict').value.trim();
  const timing = document.getElementById('jobTiming').value;
  const experience = document.getElementById('jobExperience').value;
  const education = document.getElementById('jobEducation').value;
  const workType = document.getElementById('jobWorkType').value;

  if (!title || !role || !workers || !city || !district || !timing || !experience) {
    return toast('Fill all required fields', 'error');
  }

  try {
    const res = await apiRequest('POST', '/jobs', {
      title, role, workers, city, district, timing, experience,
      education: education || 'Any', workType,
      manager: user.name, managerEmail: user.email, state: user.state
    });
    toast(res.message || 'Job posted successfully!', 'success');
    ['jobTitle','jobRole','jobWorkers','jobCity','jobDistrict'].forEach(id => { const el = document.getElementById(id); if (el) el.value = ''; });
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadManagerJobs() {
  const jobs = STATE.jobs || [];
  const html = jobs.length === 0
    ? `<div class="empty-state"><i class="fas fa-briefcase"></i><p>No jobs posted yet</p></div>`
    : jobs.map(j => `<div class="job-card"><div class="job-header"><div><h4>${escapeHtml(j.title)}</h4><p class="company">${escapeHtml(j.role)} · ${escapeHtml(j.city)} · ${j.workers} workers needed</p></div><span class="status-badge ${j.status === 'active' ? 'accepted' : 'rejected'}">${j.status}</span></div><div class="job-tags"><span class="job-tag">${escapeHtml(j.timing)}</span><span class="job-tag">${escapeHtml(j.experience)}</span><span class="job-tag">${escapeHtml(j.workType)}</span></div><div class="job-actions"><button class="btn-sm ghost" onclick="editJob(${j.id})"><i class="fas fa-edit"></i> Edit</button><button class="btn-sm danger" onclick="deleteJob(${j.id})"><i class="fas fa-trash"></i> Delete</button></div></div>`).join('');
  renderTo(['myJobsList', 'myJobsList2'], html);
}

async function deleteJob(id) {
  if (!confirm('Delete this job?')) return;
  try {
    const res = await apiRequest('DELETE', `/jobs/${id}`);
    toast(res.message || 'Job deleted', 'info');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function editJob(id) {
  const j = (STATE.jobs || []).find(x => x.id === id); if (!j) return;
  const t = prompt('Job title:', j.title); if (t === null || !t.trim()) return;
  try {
    const res = await apiRequest('PUT', `/jobs/${id}`, { title: t.trim() });
    toast(res.message || 'Job updated', 'success');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadManagerApplications() {
  const apps = STATE.applications || [];
  const c = document.getElementById('applicationsList'); if (!c) return;
  c.innerHTML = apps.length === 0
    ? `<div class="empty-state"><i class="fas fa-users"></i><p>No client requests yet</p></div>`
    : `<table class="data-table"><thead><tr><th>Client</th><th>Trust</th><th>Job</th><th>Date</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      ${apps.map(a => {
        const ts = a.workerTrustScore ?? a.workerProfile?.trustScore ?? 0;
        const tb = getTrustBadge(ts);
        const safeEmail = (a.workerEmail || '').replace(/'/g, "\\'");
        return `<tr>
          <td><button type="button" class="client-link" onclick="viewWorker('${safeEmail}', ${a.id})" title="View client details">${escapeHtml(a.workerName)} <i class="fas fa-external-link-alt" style="font-size:10px;opacity:0.7;"></i></button> ${a.quick ? '<span class="match-badge high" style="font-size:9px;">Quick</span>' : ''}</td>
          <td><span class="trust-mini ${tb.color}">${ts}</span></td>
          <td>${escapeHtml(a.jobTitle)}</td>
          <td>${timeAgo(a.date)}</td>
          <td><span class="status-badge ${a.status}">${a.status}</span></td>
          <td>${a.status === 'pending' ? `<button class="btn-sm success" onclick="respondApplication(${a.id},'accepted')">Accept</button> <button class="btn-sm danger" onclick="respondApplication(${a.id},'rejected')">Reject</button>` : `<button class="btn-sm ghost" onclick="sendOffer(${a.id})">Send Offer</button>`}</td>
        </tr>`;
      }).join('')}
    </tbody></table>`;
}

async function respondApplication(id, status) {
  try {
    const res = await apiRequest('PATCH', `/applications/${id}`, { status });
    toast(res.message || `Application ${status}`, status === 'accepted' ? 'success' : 'info');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function sendOffer(appId) {
  try {
    const res = await apiRequest('POST', '/offers', { appId });
    toast(res.message || 'Job offer sent!', 'success');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadAcceptedWorkers() {
  const apps = (STATE.applications || []).filter(a => a.status === 'accepted');
  const c = document.getElementById('acceptedList'); if (!c) return;
  c.innerHTML = apps.length === 0
    ? `<div class="empty-state"><i class="fas fa-user-check"></i><p>No accepted workers yet</p></div>`
    : apps.map(a => {
      const ts = a.workerTrustScore ?? a.workerProfile?.trustScore ?? 0;
      const tb = getTrustBadge(ts);
      const safeEmail = (a.workerEmail || '').replace(/'/g, "\\'");
      return `<div class="list-item"><div class="item-icon"><i class="fas fa-user"></i></div><div class="item-info"><h4><button type="button" class="client-link" onclick="viewWorker('${safeEmail}', ${a.id})">${escapeHtml(a.workerName)}</button> <span class="trust-mini ${tb.color}">${ts}</span></h4><p>${escapeHtml(a.jobTitle)}</p></div><button class="btn-sm ghost" onclick="viewWorker('${safeEmail}', ${a.id})">View Profile</button></div>`;
    }).join('');
}

function closeClientDetails() {
  document.getElementById('clientDetailsModal')?.remove();
}

async function viewWorker(email, appId = null) {
  const apps = STATE.applications || [];
  const app = appId
    ? apps.find(a => a.id === appId)
    : apps.find(a => (a.workerEmail || '').toLowerCase() === (email || '').toLowerCase());
  let w = app?.workerProfile;
  if (!w && email) {
    try {
      const res = await apiRequest('GET', `/users/${encodeURIComponent(email)}`);
      w = res.user;
    } catch { /* fallback to app info */ }
  }
  if (!w && !app) return;

  const name = w?.name || app?.workerName || 'Client';
  const mobile = w?.mobile || app?.workerMobile || 'Not provided';
  const clientEmail = w?.email || app?.workerEmail || email || '-';
  const addressParts = [w?.city, w?.district, w?.state].filter(Boolean);
  const address = addressParts.length ? addressParts.join(', ') : 'Not specified';
  const ts = w?.trustScore ?? app?.workerTrustScore ?? 0;
  const tb = getTrustBadge(ts);
  const safeEmail = (clientEmail || '').replace(/'/g, "\\'");
  const safeName = (name || '').replace(/'/g, "\\'");

  document.getElementById('clientDetailsModal')?.remove();
  const modalHTML = `
    <div id="clientDetailsModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='clientDetailsModal') closeClientDetails()">
      <div class="auth-card glass" style="max-width:520px; animation: slideIn 0.3s cubic-bezier(0.4,0,0.2,1);">
        <button type="button" class="close-btn" onclick="closeClientDetails()"><i class="fas fa-times"></i></button>
        <div style="display:flex; align-items:center; gap:15px; margin-bottom:20px;">
          <div class="avatar" style="width:58px;height:58px;font-size:22px;">${escapeHtml(name.charAt(0).toUpperCase())}</div>
          <div>
            <h2 style="font-size:22px;">${escapeHtml(name)} ${w?.verified ? '<i class="fas fa-check-circle" style="color:var(--success);font-size:16px;"></i>' : ''}</h2>
            <p style="color:var(--worker-primary);font-weight:600;">${escapeHtml((w?.jobRoles || []).join(', ') || 'Worker')}</p>
          </div>
        </div>
        <div class="trust-score-card" style="margin-bottom:18px;">
          <div class="trust-score-value ${tb.color}">${ts}<span>/100</span></div>
          <div class="trust-score-label"><i class="fas ${tb.icon}"></i> ${tb.label}</div>
        </div>
        <div style="background:#fffaf5; border:1px solid var(--border); border-radius:12px; padding:15px; margin-bottom:20px;">
          <div class="job-detail-row"><span>Contact Number</span><span>${mobile !== 'Not provided' ? `<a href="tel:${escapeHtml(mobile)}" style="color:var(--worker-secondary);text-decoration:none;font-weight:700;"><i class="fas fa-phone"></i> ${escapeHtml(mobile)}</a>` : mobile}</span></div>
          <div class="job-detail-row"><span>Email</span><span><a href="mailto:${escapeHtml(clientEmail)}" style="color:var(--worker-secondary);text-decoration:none;">${escapeHtml(clientEmail)}</a></span></div>
          <div class="job-detail-row"><span>Address</span><span><i class="fas fa-map-marker-alt" style="color:var(--worker-primary);"></i> ${escapeHtml(address)}</span></div>
          ${app ? `<div class="job-detail-row"><span>Requested Job</span><span>${escapeHtml(app.jobTitle)} <span class="status-badge ${app.status}" style="margin-left:6px;">${app.status}</span></span></div>` : ''}
          <div class="job-detail-row"><span>Work Type</span><span>${escapeHtml(w?.workType || '-')}</span></div>
          <div class="job-detail-row"><span>Experience</span><span>${escapeHtml(w?.experience || '-')}</span></div>
          <div class="job-detail-row"><span>Work Timings</span><span>${escapeHtml(w?.timing || '-')}</span></div>
          <div class="job-detail-row"><span>Skill Tests Passed</span><span>${escapeHtml((w?.skillTestPassed || []).join(', ') || 'None')}</span></div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <button type="button" class="btn-primary full" style="flex:1;" onclick="closeClientDetails(); messageManager('${safeEmail}','${safeName}')"><i class="fas fa-comment"></i> Message</button>
          ${app && app.status === 'pending' ? `
            <button type="button" class="btn-sm success" style="padding:12px 18px;" onclick="respondApplication(${app.id},'accepted'); closeClientDetails();"><i class="fas fa-check"></i> Accept</button>
            <button type="button" class="btn-sm danger" style="padding:12px 18px;" onclick="respondApplication(${app.id},'rejected'); closeClientDetails();"><i class="fas fa-times"></i> Reject</button>
          ` : ''}
        </div>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);
}

function loadManagerMessages() { loadMessages(); }

function loadManagerRecent() {
  const apps = (STATE.applications || []).slice(0, 5);
  const c = document.getElementById('recentAppsList'); if (!c) return;
  c.innerHTML = apps.length === 0 ? `<p class="empty-state" style="padding:20px;">No client requests yet</p>`
    : apps.map(a => {
      const safeEmail = (a.workerEmail || '').replace(/'/g, "\\'");
      return `<div class="list-item"><div class="item-icon"><i class="fas fa-user-plus"></i></div><div class="item-info"><h4><button type="button" class="client-link" onclick="viewWorker('${safeEmail}', ${a.id})">${escapeHtml(a.workerName)}</button> <span class="status-badge ${a.status}" style="font-size:10px;margin-left:4px;">${a.status}</span></h4><p>Requested: ${escapeHtml(a.jobTitle)}</p></div><span class="item-time">${timeAgo(a.date)}</span></div>`;
    }).join('');
}

function loadManagerNotifications() {
  const n = (STATE.notifications || []).slice(0, 5);
  const c = document.getElementById('notificationsList'); if (!c) return;
  c.innerHTML = n.length === 0 ? `<p class="empty-state" style="padding:20px;">No notifications</p>`
    : n.map(x => `<div class="list-item"><div class="item-icon"><i class="fas fa-bell"></i></div><div class="item-info"><h4>${escapeHtml(x.text)}</h4></div><span class="item-time">${timeAgo(x.date)}</span></div>`).join('');
}

function renderManagerNotifPopover() {
  const user = getCurrentUser(); if (!user || user.profession !== 'manager') return;
  const popover = document.getElementById('notifPopover'); if (!popover) return;
  const unread = (STATE.notifications || []).filter(x => !x.actioned).sort((a, b) => b.date - a.date);
  if (unread.length === 0) { popover.innerHTML = `<div class="notif-empty">No new notifications</div>`; return; }
  popover.innerHTML = unread.map(n => {
    if (n.type === 'application' && !n.actioned) {
      const safeEmail = (n.workerEmail || '').replace(/'/g, "\\'");
      return `<div class="notif-item" style="cursor:pointer;" onclick="viewWorker('${safeEmail}', ${n.appId})"><div class="notif-text">${escapeHtml(n.text)}</div><div class="notif-actions"><button class="btn-sm success" onclick="respondApplication(${n.appId},'accepted');event.stopPropagation()">Accept</button><button class="btn-sm danger" onclick="respondApplication(${n.appId},'rejected');event.stopPropagation()">Reject</button></div></div>`;
    }
    return `<div class="notif-item"><div class="notif-text">${escapeHtml(n.text)}</div></div>`;
  }).join('');
}

function toggleNotifPopover(e) {
  e.stopPropagation();
  renderManagerNotifPopover();
  document.getElementById('notifPopover')?.classList.toggle('open');
}

function loadManagerProfile() {
  const user = getCurrentUser(); if (!user) return;
  ['name','mobile','email','workType','experience','state','district','city','education'].forEach(f => {
    const el = document.getElementById('acc_' + f); if (el) el.value = user[f] || '';
  });
}

async function saveManagerProfile() {
  const user = getCurrentUser(); if (!user) return;
  const payload = {};
  ['name','mobile','workType','experience','state','district','city','education'].forEach(f => {
    const el = document.getElementById('acc_' + f);
    if (el) payload[f] = el.value;
  });
  try {
    const res = await apiRequest('PUT', `/users/${encodeURIComponent(user.email)}`, payload);
    setCurrentUser(res.user);
    document.getElementById('managerName').textContent = res.user.name.split(' ')[0];
    document.getElementById('managerAvatar').textContent = res.user.name.charAt(0).toUpperCase();
    toast(res.message || 'Profile updated!', 'success');
  } catch (err) {
    toast(err.message, 'error');
  }
}

// ---------- NAV ----------
function switchSection(name) {
  document.querySelectorAll('.page-section').forEach(s => s.classList.remove('active'));
  const target = document.getElementById('section-' + name); if (target) target.classList.add('active');
  document.querySelectorAll('.sidebar li').forEach(li => li.classList.toggle('active', li.dataset.section === name));
  const user = getCurrentUser(); if (!user) return;

  if (name === 'referral') loadReferralInfo();
  if (name === 'skill-test') loadSkillTestSection();
  if (name === 'wage-estimator') {
    populateWageSelectors();
    const result = document.getElementById('wageResult');
    if (result) result.style.display = 'none';
  }
  if (name === 'account') {
    if (user.profession === 'worker') loadWorkerProfile();
    else loadManagerProfile();
  }
  if (name === 'messages') loadMessages();

  document.querySelector('.sidebar')?.classList.remove('open');
  window.scrollTo(0, 0);
}

function searchJobs() {
  const q = document.getElementById('jobSearch')?.value || '';
  renderWorkerJobs(q);
}

// ---------- FEATURE 4: WAGE ESTIMATOR (UI) ----------
function populateWageSelectors() {
  const roleEl = document.getElementById('wageRole');
  const cityEl = document.getElementById('wageCity');
  if (roleEl) fillSelect(roleEl, Object.keys(WAGE_DATA), '-- Select Role --');
  if (cityEl) {
    const cities = Array.from(new Set([
      ...Object.keys(CITY_MULTIPLIER),
      ...Object.values(LOCATIONS).flatMap(d => Object.values(d).flat())
    ]));
    fillSelect(cityEl, cities, '-- Select City --');
  }
}

function updateWageEstimate() {
  const role = document.getElementById('wageRole')?.value;
  const city = document.getElementById('wageCity')?.value;
  const result = document.getElementById('wageResult');
  const range = document.getElementById('wageRange');
  if (!role || !city || !result || !range) return;
  const wage = calculateWage(role, city);
  range.textContent = `₹${wage.min} - ₹${wage.max}`;
  result.style.display = 'block';
}

// ---------- FEATURE 5: REFERRAL (UI) ----------
function submitReferral() {
  const code = document.getElementById('referralInput')?.value.trim().toUpperCase();
  if (!code) return toast('Enter a referral code', 'error');
  applyReferral(code);
}

function loadReferralInfo() {
  const user = getCurrentUser(); if (!user) return;
  const codeEl = document.getElementById('myReferralCode');
  const ptsEl = document.getElementById('myReferralPoints');
  if (codeEl) codeEl.textContent = user.referralCode || '------';
  if (ptsEl) ptsEl.textContent = user.referralPoints || 0;
}

// ---------- FEATURE 3: SKILL TEST (SECTION RENDER) ----------
function loadSkillTestSection(selectedRole) {
  const user = getCurrentUser(); if (!user) return;
  const st = document.getElementById('skillTestSection');
  const role = selectedRole || user.jobRoles?.[0] || 'Electrician';
  if (st) st.innerHTML = renderSkillTest(role);
}

async function updateLandingStats() {
  try {
    const stats = await apiRequest('GET', '/stats');
    setText('landingWorkersCount', stats.workers ?? 0);
    setText('landingManagersCount', stats.managers ?? 0);
    setText('landingJobsCount', stats.jobs ?? 0);
  } catch { /* server may not be started when viewing static file */ }
}

function syncDashboardData() {
  if (document.getElementById('landingPage')) updateLandingStats();
  if (document.body.classList.contains('worker-theme')) {
    const currentSearch = document.getElementById('jobSearch')?.value || '';
    syncWorkerDashboard(currentSearch);
  }
  if (document.body.classList.contains('manager-theme')) {
    syncManagerDashboard();
  }
}

async function syncLanguagePref() {
  try {
    const prefs = await apiRequest('GET', '/prefs');
    if (prefs?.lang && prefs.lang !== currentLang) applyLanguage(prefs.lang);
  } catch { /* ignore if offline */ }
}

window.addEventListener('storage', (e) => {
  if (e.key === 'wc_lang' && e.newValue) applyLanguage(e.newValue);
});
window.addEventListener('focus', () => {
  const saved = localStorage.getItem('wc_lang') || 'en';
  if (saved !== currentLang) applyLanguage(saved);
  syncLanguagePref();
  syncDashboardData();
});

window.addEventListener('DOMContentLoaded', () => {
  applyLanguage(currentLang);
  syncLanguagePref();
  if (document.getElementById('loadingScreen')) initLoading();
  if (document.getElementById('landingPage')) updateLandingStats();
  if (document.body.classList.contains('worker-theme')) initWorkerDashboard();
  if (document.body.classList.contains('manager-theme')) initManagerDashboard();

  setInterval(() => {
    if (document.visibilityState === 'visible') {
      syncLanguagePref();
      syncDashboardData();
    }
  }, 4000);

  const indicator = document.querySelector('.scroll-indicator');
  if (indicator) {
    window.addEventListener('scroll', () => {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      indicator.style.width = h > 0 ? Math.min((window.scrollY / h) * 100, 100) + '%' : '0%';
    }, { passive: true });
  }

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.classList.add('reveal-visible');
        observer.unobserve(e.target);
      }
    });
  }, { threshold: 0.15 });
  document.querySelectorAll('.reveal, .reveal-stagger').forEach(el => observer.observe(el));

  document.querySelectorAll('.btn-primary, .btn-outline, .btn-sm').forEach(btn => {
    btn.addEventListener('click', () => {
      btn.classList.add('glow-pulse');
      setTimeout(() => btn.classList.remove('glow-pulse'), 600);
    });
  });
});
