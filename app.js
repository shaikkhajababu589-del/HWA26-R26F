// ============================================
// WORKCONNECT v4 — API-BACKED CLIENT (HTML + NODE.JS + PYTHON SUPABASE)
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
  notifications: [],
  payments: [],
  paymentSummary: {},
  callLogs: [],
  cityCoords: {},
  nearbyOnly: false,
  lastPostedJobId: null,
  checkinModes: {},
  attendanceDrafts: {}
};

async function apiRequest(method, endpoint, body = null) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('wc_token');
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const opts = { method, headers };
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
  en: {
    nav_features:"Features", nav_how:"How it Works", nav_login:"Login", nav_admin_login:"Admin Login", nav_start:"Get Started",
    hero_badge:"#1 Worker Platform", hero_h1a:"Connect. Work.", hero_h1b:"Succeed.",
    hero_p:"The modern platform connecting skilled workers with managers. Post jobs, hire talent, and grow your career — all in one place.",
    hero_start:"Get Started", hero_login:"Login", stat_workers:"Workers", stat_managers:"Managers", stat_jobs:"Jobs Posted",
    cat_construction:"Construction", cat_plumbing:"Plumbing", cat_electrician:"Electrician", cat_painting:"Painting",
    feat_label:"Why Us", feat_h2:"Why Choose WorkConnect?", feat_sub:"Built for workers who take pride in their craft",
    feat1_t:"Instant Connect", feat1_d:"Connect directly with employers and workers in seconds.",
    feat2_t:"Trusted & Secure", feat2_d:"Verified profiles, secure messaging, and full privacy.",
    feat3_t:"Direct Messaging", feat3_d:"Two-way chat between workers and managers.",
    feat4_t:"Track Progress", feat4_d:"Monitor applications and recruitment in real-time.",
    how_label:"Simple Steps", how_h2:"How it Works", how_sub:"Get started in under 2 minutes",
    step1_t:"Register", step1_d:"Sign up as Worker or Manager", step2_t:"Complete Profile", step2_d:"Add your skills and preferences",
    step3_t:"Connect", step3_d:"Find jobs or post opportunities", step4_t:"Get Hired", step4_d:"Start working together",
    login_h:"Welcome Back", login_sub:"Login to continue", lbl_email:"Email", lbl_email_phone:"Email or Phone Number",
    lbl_password:"Password", forgot:"Forgot Password?", btn_login:"Login", no_acc:"Don't have an account?",
    btn_register:"Register", signup_h:"Create Account", signup_sub:"Choose your role to continue",
    role_worker:"Worker", role_manager:"Employer / Manager", role_admin:"Admin (Security & Reports)",
    have_acc:"Already have an account?", btn_login_link:"Login",
    wr_h:"Worker Sign Up", wr_sub:"Find jobs that match your skills",
    mr_h:"Manager Sign Up", mr_sub:"Post jobs & hire skilled workers",
    lbl_fullname:"Full Name *", lbl_mobile:"Mobile Number *", lbl_jobrole:"Job Role *",
    lbl_worktype:"Work Type *", lbl_experience:"Experience *", lbl_state:"State *", lbl_district:"District *",
    lbl_city:"City *", lbl_timing:"Work Timings *", lbl_education:"Education (Optional)", lbl_workers_needed:"Workers Required",
    wt_full:"Full Time", wt_part:"Part Time", wt_contract:"Contract", wt_daily:"Daily Wage", exp_fresher:"Fresher",
    btn_create:"Create Account", forgot_h:"Reset Password", forgot_sub:"Enter your registered email to receive an OTP",
    btn_send_otp:"Send OTP", lbl_otp:"Enter 6-Digit OTP", lbl_newpass:"New Password", btn_reset:"Reset Password",
    back_login:"Back to Login", change_role:"Change Role", resend_otp:"Resend OTP", change_email:"Change Email",
    welcome_prefix:"Welcome,", menu_dashboard:"Dashboard", menu_find_jobs:"Find Jobs", menu_applications:"Applications",
    menu_saved:"Saved Jobs", menu_offers:"Job Offers", menu_payments:"Payments", menu_messages:"Messages",
    menu_skill_test:"Skill Test", menu_wage_estimator:"Wage Estimator", menu_referrals:"Referrals", menu_account:"Account",
    menu_logout:"Logout", menu_post_job:"Post a Job", menu_my_jobs:"My Job Posts", menu_client_requests:"Client Requests",
    menu_accepted_workers:"Confirmed Workers", menu_overview:"Overview", menu_reports:"Misuse Reports",
    menu_audit:"Audit Trail", menu_benchmark:"Ranking Benchmark",
    stat_available:"Available Jobs", stat_nearby:"Nearby ≤ 5 km", stat_applied:"Applied", stat_pending:"Pending",
    stat_accepted:"Confirmed", stat_checked_in:"Checked In", stat_total_paid:"Total Paid", stat_rejected:"Rejected",
    stat_saved:"Saved Jobs", stat_active_jobs:"Active Jobs", stat_pending_review:"Pending Review",
    stat_total_users:"Total Users", stat_employers:"Employers", stat_open_reports:"Open Reports", stat_audit_events:"Audit Events",
    rec_jobs_ai:"Recommended Jobs (AI Match)", view_all:"View All", recent_activity:"Recent Activity",
    trust_score:"Trust Score", profile_completion:"Profile Completion", complete_profile:"Complete Profile",
    smart_matches:"Smart Matches", notifications:"Notifications", btn_search:"Search", btn_browse_all:"Browse All",
    btn_voice_search:"Voice Search", btn_voice_register:"Speak to Register (Voice)",
    btn_nearby_filter:"Nearby ≤ 5 km", btn_use_gps:"Use My GPS", btn_find:"Find", btn_lookup:"Lookup",
    my_applications:"My Applications", my_bookings:"My Bookings & Attendance", conversations:"Conversations",
    select_conversation:"Select a conversation", select_contact_msg:"Select a contact to start messaging",
    skill_cert_test:"Skill Certification Test", daily_wage_est:"Daily Wage Estimator",
    wage_sub:"Estimate expected daily wages based on your job role and city.",
    wage_sub_mgr:"Estimate market daily wages when budgeting for new hires.",
    lbl_jobrole_plain:"Job Role", lbl_city_plain:"City", btn_estimate_wage:"Estimate Wage",
    wage_range_lbl:"Estimated Daily Wage Range", referral_program:"Referral Program", your_ref_code:"Your Referral Code",
    ref_sub:"Share your code with friends. Earn 50 points when they apply it!",
    total_ref_points:"Total Referral Points", have_ref_code:"Have a Referral Code?", btn_apply:"Apply",
    account_settings:"Account Settings", lbl_fullname_plain:"Full Name", lbl_mobile_plain:"Mobile Number",
    lbl_jobroles_csv:"Job Roles (comma separated)", lbl_worktype_plain:"Work Type", lbl_experience_plain:"Experience",
    lbl_state_plain:"State", lbl_district_plain:"District", lbl_education_plain:"Education",
    lbl_village:"Village / Locality", lbl_pincode:"Pincode (when GPS off)",
    lbl_live_location:"Live Location (for 5 km nearby job alerts)", lbl_default_coords:"Default Site Coordinates",
    lbl_site_coords:"Site GPS Coordinates (alerts workers within radius)", lbl_lat:"Latitude", lbl_lng:"Longitude",
    lbl_wage_amount:"Wage Amount (₹) *", lbl_wage_unit:"Wage Unit *", lbl_site_location:"Site Location / Address / Landmark *",
    unit_day:"Per Day", unit_hour:"Per Hour", unit_job:"Per Job (Fixed)",
    voice_note_title:"Voice Note for Workers (optional, up to 60 seconds)",
    voice_note_hint:"Explain work details in Telugu, English, or Hindi so workers who prefer listening can play it.",
    btn_record:"Record Voice Note", btn_stop:"Stop", btn_clear:"Clear",
    notify_nearby_lbl:"Notify Workers Within 5 km", notify_nearby_sub:"(Check to alert nearby workers when posting)",
    save_profile:"Save Profile", btn_verify_otp:"Verify Account (OTP)",
    switch_to_manager:"Switch to Manager", switch_to_worker:"Switch to Worker",
    post_new_job:"Post a New Job", post_new_job_short:"Post New Job", lbl_job_title:"Job Title (Optional)",
    lbl_exp_needed:"Experience Needed", post_job:"Post Job",
    btn_view_benchmark:"View 30-Case Ranking Benchmark", btn_refresh:"Refresh",
    menu_worker_details:"Worker Details", wd_page_title:"Worker Details & Ranking",
    wd_select_job:"Select Job to Rank Workers", wd_formula_lbl:"Ranking Formula:",
    wd_min_wage_title:"Minimum Wage Check", wd_check_wage_btn:"Check Minimum Wage",
    wd_ranked_list_title:"Ranked Workers (Top 3 Reasons Shown)",
    wd_top3_title:"Top 3 Recommended Workers",
    admin_heading:"Admin Security & Audit,", admin_users_title:"Registered Users (Personal phones masked)",
    admin_reports_title:"Misuse & Safety Reports", admin_audit_title:"Security Audit Trail",
    admin_benchmark_title:"30-Case Ranking Benchmark",
    admin_menu_users:"Users & Roles", admin_health_title:"Platform Health & Verification",
    admin_quick_actions:"Quick Actions", admin_recent_audit:"Recent Security Events",
    accepted_title:"Confirmed Workers — Call, Attendance & Pay",
    voice_on:"Voice On", voice_off:"Voice Off", btn_guide:"Guide", btn_listen:"Listen",
    ph_search_jobs:"Search by role, title, city, or district...", ph_chat:"Type a message...",
    ph_ref_code:"Enter referral code", ph_site_location:"e.g., Near Bus Stand, Brodipet 4th Lane",
    ph_village:"e.g., Brodipet", footer_copy:"© 2026 WorkConnect. All rights reserved.",
    skip_to_main:"Skip to main content",
    onb_title:"Quick Guide", onb_step_of:"Step {cur} of {total}",
    onb_prev:"Back", onb_next:"Next", onb_skip:"Skip", onb_finish:"Start Using App", onb_read:"Read Aloud",
    onb1_t:"1. Choose Language & Voice", onb1_d:"Use the EN / తె / हि switch at the top to change language. Turn on Voice On to hear important alerts read aloud.",
    onb2_t:"2. Complete Your Profile", onb2_d:"Add your job role, village or pincode, or tap Use My GPS so nearby employers and jobs within 5 km can find you.",
    onb3_t:"3. Find Nearby Jobs & Listen", onb3_d:"Tap Find Jobs or Nearby ≤ 5 km. Use Voice Search and tap Listen on any job card to hear the wage and location.",
    onb4_t:"4. Apply, Confirm & Talk Safely", onb4_d:"Tap Apply on a job. Once confirmed, both sides get Masked Call and In-App Chat without exposing personal phone numbers.",
    onb5_t:"5. Attendance (OTP/QR) & Payment", onb5_d:"Check in at the work site with the 6-digit OTP or QR code. After work, your payment receipt shows amount and date.",
    onb_m1_t:"1. Choose Language & Voice", onb_m1_d:"Switch between English, Telugu, and Hindi anytime. Turn on Voice On to hear alerts and confirmations aloud.",
    onb_m2_t:"2. Post a Job Quickly", onb_m2_d:"Pick Job Role, Wage, Site Location, and optionally record a 60s Voice Note. Check Notify Workers Within 5 km before posting.",
    onb_m3_t:"3. Review Ranked Workers", onb_m3_d:"See applicants ranked by skill match, distance, rating, and reliability — with the top 3 reasons shown for each worker.",
    onb_m4_t:"4. Confirm & Connect Safely", onb_m4_d:"Confirm a worker to unlock Masked Call and In-App Chat while keeping personal phone numbers private.",
    onb_m5_t:"5. Site OTP/QR & Mark Paid", onb_m5_d:"Share the 6-digit OTP or QR code at the site for attendance. Mark payment Paid with amount and date for a digital receipt."
  },
  te: {
    nav_features:"ఫీచర్లు", nav_how:"ఎలా పనిచేస్తుంది", nav_login:"లాగిన్", nav_admin_login:"అడ్మిన్ లాగిన్", nav_start:"ప్రారంభించండి",
    hero_badge:"#1 వర్కర్ ప్లాట్‌ఫారమ్", hero_h1a:"కనెక్ట్ అవ్వండి. పని చేయండి.", hero_h1b:"విజయవంతం అవ్వండి.",
    hero_p:"నైపుణ్యం ఉన్న కార్మికులను మేనేజర్లతో కలిపే ఆధునిక వేదిక. ఉద్యోగాలు పోస్ట్ చేయండి, ప్రతిభను నియమించుకోండి మరియు మీ కెరీర్‌ను పెంచుకోండి.",
    hero_start:"ప్రారంభించండి", hero_login:"లాగిన్", stat_workers:"కార్మికులు", stat_managers:"మేనేజర్లు", stat_jobs:"ఉద్యోగాలు",
    cat_construction:"నిర్మాణం", cat_plumbing:"ప్లంబింగ్", cat_electrician:"ఎలక్ట్రీషియన్", cat_painting:"పెయింటింగ్",
    feat_label:"మా ప్రత్యేకత", feat_h2:"WorkConnect ఎందుకు ఎంచుకోవాలి?", feat_sub:"తమ పనిపై గర్వపడే కార్మికుల కోసం",
    feat1_t:"తక్షణ కనెక్షన్", feat1_d:"యజమానులు మరియు కార్మికులతో నేరుగా కనెక్ట్ అవ్వండి.",
    feat2_t:"నమ్మకమైన & సురక్షితం", feat2_d:"ధృవీకరించిన ప్రొఫైళ్లు, సురక్షిత మెసేజింగ్ మరియు పూర్తి గోప్యత.",
    feat3_t:"నేరు మెసేజింగ్", feat3_d:"కార్మికులు మరియు మేనేజర్ల మధ్య ద్విముఖ చాట్.",
    feat4_t:"ప్రగతిని ట్రాక్ చేయండి", feat4_d:"దరఖాస్తులు మరియు నియామకాన్ని నిజ-సమయంలో పర్యవేక్షించండి.",
    how_label:"సులభ దశలు", how_h2:"ఎలా పనిచేస్తుంది", how_sub:"2 నిమిషాల్లో ప్రారంభించండి",
    step1_t:"నమోదు", step1_d:"వర్కర్ లేదా మేనేజర్‌గా సైన్ అప్ చేయండి", step2_t:"ప్రొఫైల్ పూర్తి చేయండి", step2_d:"మీ నైపుణ్యాలు మరియు ప్రాధాన్యతలను జోడించండి",
    step3_t:"కనెక్ట్ అవ్వండి", step3_d:"ఉద్యోగాలు కనుగొనండి లేదా అవకాశాలను పోస్ట్ చేయండి", step4_t:"నియామకం పొందండి", step4_d:"కలిసి పని చేయడం ప్రారంభించండి",
    login_h:"తిరిగి స్వాగతం", login_sub:"కొనసాగించడానికి లాగిన్ అవ్వండి", lbl_email:"ఇమెయిల్", lbl_email_phone:"ఇమెయిల్ లేదా ఫోన్ నంబర్",
    lbl_password:"పాస్‌వర్డ్", forgot:"పాస్‌వర్డ్ మర్చిపోయారా?", btn_login:"లాగిన్", no_acc:"ఖాతా లేదా?",
    btn_register:"నమోదు చేయండి", signup_h:"ఖాతా సృష్టించండి", signup_sub:"కొనసాగించడానికి మీ పాత్రను ఎంచుకోండి",
    role_worker:"వర్కర్", role_manager:"యజమాని / మేనేజర్", role_admin:"అడ్మిన్ (భద్రత & నివేదికలు)",
    have_acc:"ఇప్పటికే ఖాతా ఉందా?", btn_login_link:"లాగిన్",
    wr_h:"వర్కర్ సైన్ అప్", wr_sub:"మీ నైపుణ్యాలకు సరిపోయే ఉద్యోగాలను కనుగొనండి",
    mr_h:"మేనేజర్ సైన్ అప్", mr_sub:"ఉద్యోగాలు పోస్ట్ చేయండి & నైపుణ్యం ఉన్న కార్మికులను నియమించుకోండి",
    lbl_fullname:"పూర్తి పేరు *", lbl_mobile:"మొబైల్ నంబర్ *", lbl_jobrole:"ఉద్యోగ పాత్ర *",
    lbl_worktype:"పని రకం *", lbl_experience:"అనుభవం *", lbl_state:"రాష్ట్రం *", lbl_district:"జిల్లా *",
    lbl_city:"నగరం *", lbl_timing:"పని సమయాలు *", lbl_education:"విద్య (ఐచ్ఛికం)", lbl_workers_needed:"అవసరమైన కార్మికులు",
    wt_full:"పూర్తి సమయం", wt_part:"పార్ట్ టైమ్", wt_contract:"కాంట్రాక్ట్", wt_daily:"రోజువారీ వేతనం", exp_fresher:"ఫ్రెషర్",
    btn_create:"ఖాతా సృష్టించండి", forgot_h:"పాస్‌వర్డ్ రీసెట్", forgot_sub:"OTP పొందడానికి మీ నమోదు చేసిన ఇమెయిల్ నమోదు చేయండి",
    btn_send_otp:"OTP పంపండి", lbl_otp:"6-అంకెల OTP నమోదు చేయండి", lbl_newpass:"కొత్త పాస్‌వర్డ్", btn_reset:"పాస్‌వర్డ్ రీసెట్",
    back_login:"లాగిన్‌కు తిరిగి వెళ్ళండి", change_role:"పాత్ర మార్చండి", resend_otp:"OTP మళ్లీ పంపండి", change_email:"ఇమెయిల్ మార్చండి",
    welcome_prefix:"స్వాగతం,", menu_dashboard:"డాష్‌బోర్డ్", menu_find_jobs:"ఉద్యోగాలు వెతకండి", menu_applications:"దరఖాస్తులు",
    menu_saved:"సేవ్ చేసినవి", menu_offers:"ఉద్యోగ ఆఫర్లు", menu_payments:"చెల్లింపులు", menu_messages:"సందేశాలు",
    menu_skill_test:"స్కిల్ టెస్ట్", menu_wage_estimator:"వేతన అంచనా", menu_referrals:"రిఫరల్స్", menu_account:"ఖాతా",
    menu_logout:"లాగ్అవుట్", menu_post_job:"ఉద్యోగం పోస్ట్ చేయండి", menu_my_jobs:"నా ఉద్యోగ పోస్ట్‌లు", menu_client_requests:"క్లయింట్ అభ్యర్థనలు",
    menu_accepted_workers:"నిర్ధారించిన కార్మికులు", menu_overview:"సమీక్ష", menu_reports:"దుర్వినియోగ నివేదికలు",
    menu_audit:"ఆడిట్ ట్రయల్", menu_benchmark:"ర్యాంకింగ్ బెంచ్‌మార్క్",
    stat_available:"అందుబాటులో ఉన్న ఉద్యోగాలు", stat_nearby:"సమీపంలో ≤ 5 కి.మీ", stat_applied:"దరఖాస్తు", stat_pending:"పెండింగ్",
    stat_accepted:"నిర్ధారించినవి", stat_checked_in:"చెక్-ఇన్", stat_total_paid:"మొత్తం చెల్లింపు", stat_rejected:"తిరస్కరించినవి",
    stat_saved:"సేవ్ చేసిన ఉద్యోగాలు", stat_active_jobs:"యాక్టివ్ ఉద్యోగాలు", stat_pending_review:"సమీక్షలో ఉన్నాయి",
    stat_total_users:"మొత్తం వినియోగదారులు", stat_employers:"యజమానులు", stat_open_reports:"తెరిచిన నివేదికలు", stat_audit_events:"ఆడిట్ ఘటనలు",
    rec_jobs_ai:"సిఫార్సు చేసిన ఉద్యోగాలు (AI మ్యాచ్)", view_all:"అన్నీ చూడండి", recent_activity:"ఇటీవలి కార్యకలాపం",
    trust_score:"నమ్మక స్కోరు", profile_completion:"ప్రొఫైల్ పూర్తి", complete_profile:"ప్రొఫైల్ పూర్తి చేయండి",
    smart_matches:"స్మార్ట్ మ్యాచ్‌లు", notifications:"నోటిఫికేషన్లు", btn_search:"వెతకండి", btn_browse_all:"అన్నీ చూడండి",
    btn_voice_search:"వాయిస్ శోధన", btn_voice_register:"తెలుగులో మాట్లాడి నమోదు చేయండి",
    btn_nearby_filter:"సమీపంలో ≤ 5 కి.మీ", btn_use_gps:"నా GPS వాడండి", btn_find:"కనుగొనండి", btn_lookup:"వెతకండి",
    my_applications:"నా దరఖాస్తులు", my_bookings:"నా బుకింగ్‌లు & హాజరు", conversations:"సంభాషణలు",
    select_conversation:"సంభాషణను ఎంచుకోండి", select_contact_msg:"సందేశం పంపడానికి కాంటాక్ట్‌ను ఎంచుకోండి",
    skill_cert_test:"నైపుణ్య ధృవీకరణ పరీక్ష", daily_wage_est:"రోజువారీ వేతన అంచనా",
    wage_sub:"మీ ఉద్యోగ పాత్ర మరియు నగరం ఆధారంగా రోజువారీ వేతనాన్ని అంచనా వేయండి.",
    wage_sub_mgr:"కొత్త నియామకాల బడ్జెట్ కోసం రోజువారీ వేతనాన్ని అంచనా వేయండి.",
    lbl_jobrole_plain:"ఉద్యోగ పాత్ర", lbl_city_plain:"నగరం", btn_estimate_wage:"వేతనం అంచనా వేయండి",
    wage_range_lbl:"అంచనా వేసిన రోజువారీ వేతనం", referral_program:"రిఫరల్ ప్రోగ్రామ్", your_ref_code:"మీ రిఫరల్ కోడ్",
    ref_sub:"మీ కోడ్‌ను స్నేహితులతో పంచుకోండి. వారు ఉపయోగిస్తే 50 పాయింట్లు పొందండి!",
    total_ref_points:"మొత్తం రిఫరల్ పాయింట్లు", have_ref_code:"రిఫరల్ కోడ్ ఉందా?", btn_apply:"వర్తింపజేయండి",
    account_settings:"ఖాతా సెట్టింగ్‌లు", lbl_fullname_plain:"పూర్తి పేరు", lbl_mobile_plain:"మొబైల్ నంబర్",
    lbl_jobroles_csv:"ఉద్యోగ పాత్రలు (కామాతో)", lbl_worktype_plain:"పని రకం", lbl_experience_plain:"అనుభవం",
    lbl_state_plain:"రాష్ట్రం", lbl_district_plain:"జిల్లా", lbl_education_plain:"విద్య",
    lbl_village:"గ్రామం / ప్రాంతం", lbl_pincode:"పిన్‌కోడ్ (GPS ఆఫ్ ఉన్నప్పుడు)",
    lbl_live_location:"లైవ్ లొకేషన్ (5 కి.మీ సమీప ఉద్యోగ అలర్ట్‌ల కోసం)", lbl_default_coords:"డిఫాల్ట్ సైట్ కోఆర్డినేట్లు",
    lbl_site_coords:"సైట్ GPS కోఆర్డినేట్లు (సమీప కార్మికులకు అలర్ట్)", lbl_lat:"అక్షాంశం (Latitude)", lbl_lng:"రేఖాంశం (Longitude)",
    lbl_wage_amount:"వేతనం (₹) *", lbl_wage_unit:"వేతన యూనిట్ *", lbl_site_location:"పని స్థలం / చిరునామా / ల్యాండ్‌మార్క్ *",
    unit_day:"రోజుకు", unit_hour:"గంటకు", unit_job:"పనికి (స్థిరమైనది)",
    voice_note_title:"కార్మికుల కోసం వాయిస్ నోట్ (ఐచ్ఛికం, గరిష్టంగా 60 సెకన్లు)",
    voice_note_hint:"తెలుగు, హిందీ లేదా ఇంగ్లీష్‌లో పని వివరాలు చెప్పండి.",
    btn_record:"వాయిస్ నోట్ రికార్డ్", btn_stop:"ఆపండి", btn_clear:"తొలగించు",
    notify_nearby_lbl:"5 కి.మీ లోపు కార్మికులకు తెలియజేయండి", notify_nearby_sub:"(పోస్ట్ చేసేటప్పుడు సమీప కార్మికులకు అలర్ట్ పంపడానికి టిక్ చేయండి)",
    save_profile:"ప్రొఫైల్ సేవ్ చేయండి", btn_verify_otp:"ఖాతా ధృవీకరణ (OTP)",
    switch_to_manager:"మేనేజర్‌గా మారండి", switch_to_worker:"వర్కర్‌గా మారండి",
    post_new_job:"కొత్త ఉద్యోగం పోస్ట్ చేయండి", post_new_job_short:"కొత్త ఉద్యోగం పోస్ట్", lbl_job_title:"ఉద్యోగ శీర్షిక (ఐచ్ఛికం)",
    lbl_exp_needed:"అవసరమైన అనుభవం", post_job:"ఉద్యోగం పోస్ట్ చేయండి",
    btn_view_benchmark:"30-కేస్ ర్యాంకింగ్ బెంచ్‌మార్క్ చూడండి", btn_refresh:"రిఫ్రెష్",
    menu_worker_details:"కార్మికుల వివరాలు", wd_page_title:"కార్మికుల వివరాలు & ర్యాంకింగ్",
    wd_select_job:"ర్యాంకింగ్ కోసం ఉద్యోగాన్ని ఎంచుకోండి", wd_formula_lbl:"ర్యాంకింగ్ సూత్రం:",
    wd_min_wage_title:"కనీస వేతన తనిఖీ", wd_check_wage_btn:"కనీస వేతనం తనిఖీ చేయండి",
    wd_ranked_list_title:"ర్యాంక్ చేసిన కార్మికులు (టాప్ 3 కారణాలు)",
    wd_top3_title:"టాప్ 3 సిఫార్సు చేసిన కార్మికులు",
    admin_heading:"అడ్మిన్ భద్రత & ఆడిట్,", admin_users_title:"నమోదైన వినియోగదారులు (ఫోన్లు మాస్క్ చేయబడ్డాయి)",
    admin_reports_title:"దుర్వినియోగ & భద్రతా నివేదికలు", admin_audit_title:"భద్రతా ఆడిట్ ట్రయల్",
    admin_benchmark_title:"30-కేస్ ర్యాంకింగ్ బెంచ్‌మార్క్",
    admin_menu_users:"వినియోగదారులు & పాత్రలు", admin_health_title:"ప్లాట్‌ఫారమ్ ఆరోగ్యం & ధృవీకరణ",
    admin_quick_actions:"త్వరిత చర్యలు", admin_recent_audit:"ఇటీవలి భద్రతా ఘటనలు",
    accepted_title:"నిర్ధారించిన కార్మికులు — కాల్, హాజరు & చెల్లింపు",
    voice_on:"వాయిస్ ఆన్", voice_off:"వాయిస్ ఆఫ్", btn_guide:"గైడ్", btn_listen:"వినండి",
    ph_search_jobs:"పాత్ర, నగరం లేదా జిల్లా ద్వారా వెతకండి...", ph_chat:"సందేశం టైప్ చేయండి...",
    ph_ref_code:"రిఫరల్ కోడ్ నమోదు చేయండి", ph_site_location:"ఉదా: బస్ స్టాండ్ దగ్గర, బ్రాడీపేట 4వ లేన్",
    ph_village:"ఉదా: బ్రాడీపేట", footer_copy:"© 2026 WorkConnect. అన్ని హక్కులు రిజర్వ్ చేయబడ్డాయి.",
    skip_to_main:"ప్రధాన కంటెంట్‌కు వెళ్ళండి",
    onb_title:"త్వరిత గైడ్", onb_step_of:"దశ {cur} / {total}",
    onb_prev:"వెనుకకు", onb_next:"తదుపరి", onb_skip:"దాటవేయండి", onb_finish:"యాప్ ప్రారంభించండి", onb_read:"చదివి వినిపించండి",
    onb1_t:"1. భాష & వాయిస్ ఎంచుకోండి", onb1_d:"పైన ఉన్న EN / తె / हि బటన్ ద్వారా భాషను మార్చండి. ముఖ్యమైన అలర్ట్‌లను వినడానికి వాయిస్ ఆన్ చేయండి.",
    onb2_t:"2. మీ ప్రొఫైల్ పూర్తి చేయండి", onb2_d:"మీ ఉద్యోగ పాత్ర, గ్రామం లేదా పిన్‌కోడ్ నమోదు చేయండి లేదా GPS వాడి 5 కి.మీ సమీప ఉద్యోగాలను పొందండి.",
    onb3_t:"3. సమీప ఉద్యోగాలు వెతికి వినండి", onb3_d:"ఉద్యోగాలు వెతకండి లేదా సమీపంలో ≤ 5 కి.మీ నొక్కండి. వాయిస్ శోధన వాడి ప్రతి కార్డుపై 'వినండి' నొక్కండి.",
    onb4_t:"4. దరఖాస్తు చేసి సురక్షితంగా మాట్లాడండి", onb4_d:"ఉద్యోగానికి దరఖాస్తు చేయండి. నిర్ధారించిన తర్వాత మాస్క్డ్ కాల్ మరియు ఇన్-యాప్ చాట్ తెరుచుకుంటుంది.",
    onb5_t:"5. హాజరు (OTP/QR) & చెల్లింపు", onb5_d:"పని స్థలంలో 6-అంకెల OTP లేదా QR కోడ్‌తో హాజరు వేయండి. పని పూర్తయ్యాక చెల్లింపు రసీదు లభిస్తుంది.",
    onb_m1_t:"1. భాష & వాయిస్ ఎంచుకోండి", onb_m1_d:"ఎప్పుడైనా ఇంగ్లీష్, తెలుగు లేదా హిందీలోకి మారండి. అలర్ట్‌లు వినడానికి వాయిస్ ఆన్ చేయండి.",
    onb_m2_t:"2. త్వరగా ఉద్యోగం పోస్ట్ చేయండి", onb_m2_d:"పాత్ర, వేతనం, స్థలం నమోదు చేసి అవసరమైతే 60 సెకన్ల వాయిస్ నోట్ జత చేయండి. 5 కి.మీ అలర్ట్ టిక్ చేయండి.",
    onb_m3_t:"3. ర్యాంక్ చేసిన కార్మికులు", onb_m3_d:"నైపుణ్యం, దూరం, రేటింగ్ మరియు విశ్వసనీయత ఆధారంగా టాప్ 3 కారణాలతో కార్మికులను చూడండి.",
    onb_m4_t:"4. నిర్ధారించి సురక్షితంగా మాట్లాడండి", onb_m4_d:"కార్మికుడిని నిర్ధారించిన తర్వాత ఫోన్ నంబర్లు దాచిపెట్టి మాస్క్డ్ కాల్ & చాట్ చేయండి.",
    onb_m5_t:"5. OTP/QR హాజరు & చెల్లింపు", onb_m5_d:"హాజరు కోసం 6-అంకెల OTP లేదా QR షేర్ చేయండి. పని తర్వాత మొత్తం & తేదీతో Paid గుర్తించండి."
  },
  hi: {
    nav_features:"विशेषताएं", nav_how:"यह कैसे काम करता है", nav_login:"लॉगिन", nav_admin_login:"एडमिन लॉगिन", nav_start:"शुरू करें",
    hero_badge:"#1 वर्कर प्लेटफॉर्म", hero_h1a:"जुड़ें। काम करें।", hero_h1b:"सफल हों।",
    hero_p:"कुशल श्रमिकों को प्रबंधकों से जोड़ने वाला आधुनिक मंच। नौकरियां पोस्ट करें, प्रतिभा को नियुक्त करें और अपना करियर बढ़ाएं।",
    hero_start:"शुरू करें", hero_login:"लॉगिन", stat_workers:"श्रमिक", stat_managers:"प्रबंधक", stat_jobs:"नौकरियां",
    cat_construction:"निर्माण", cat_plumbing:"प्लंबिंग", cat_electrician:"इलेक्ट्रीशियन", cat_painting:"पेंटिंग",
    feat_label:"हमारी खासियत", feat_h2:"WorkConnect क्यों चुनें?", feat_sub:"उन श्रमिकों के लिए जो अपने काम पर गर्व करते हैं",
    feat1_t:"तत्काल कनेक्शन", feat1_d:"नियोक्ताओं और श्रमिकों से सीधे जुड़ें।",
    feat2_t:"विश्वसनीय और सुरक्षित", feat2_d:"सत्यापित प्रोफाइल, सुरक्षित मैसेजिंग और पूर्ण गोपनीयता।",
    feat3_t:"सीधा संदेश", feat3_d:"श्रमिकों और प्रबंधकों के बीच दो-तरफा चैट।",
    feat4_t:"प्रगति ट्रैक करें", feat4_d:"आवेदनों और भर्ती की वास्तविक समय में निगरानी करें।",
    how_label:"सरल कदम", how_h2:"यह कैसे काम करता है", how_sub:"2 मिनट में शुरू करें",
    step1_t:"पंजीकरण", step1_d:"वर्कर या मैनेजर के रूप में साइन अप करें", step2_t:"प्रोफाइल पूरा करें", step2_d:"अपने कौशल और प्राथमिकताएं जोड़ें",
    step3_t:"जुड़ें", step3_d:"नौकरियां खोजें या अवसर पोस्ट करें", step4_t:"नियुक्ति पाएं", step4_d:"साथ काम करना शुरू करें",
    login_h:"वापस स्वागत है", login_sub:"जारी रखने के लिए लॉगिन करें", lbl_email:"ईमेल", lbl_email_phone:"ईमेल या फोन नंबर",
    lbl_password:"पासवर्ड", forgot:"पासवर्ड भूल गए?", btn_login:"लॉगिन", no_acc:"खाता नहीं है?",
    btn_register:"पंजीकरण", signup_h:"खाता बनाएं", signup_sub:"जारी रखने के लिए अपनी भूमिका चुनें",
    role_worker:"वर्कर", role_manager:"नियोक्ता / मैनेजर", role_admin:"एडमिन (सुरक्षा और रिपोर्ट)",
    have_acc:"पहले से खाता है?", btn_login_link:"लॉगिन",
    wr_h:"वर्कर साइन अप", wr_sub:"अपने कौशल से मेल खाने वाली नौकरियां खोजें",
    mr_h:"मैनेजर साइन अप", mr_sub:"नौकरियां पोस्ट करें और कुशल श्रमिकों को नियुक्त करें",
    lbl_fullname:"पूरा नाम *", lbl_mobile:"मोबाइल नंबर *", lbl_jobrole:"नौकरी की भूमिका *",
    lbl_worktype:"कार्य प्रकार *", lbl_experience:"अनुभव *", lbl_state:"राज्य *", lbl_district:"जिला *",
    lbl_city:"शहर *", lbl_timing:"कार्य समय *", lbl_education:"शिक्षा (वैकल्पिक)", lbl_workers_needed:"आवश्यक श्रमिक",
    wt_full:"पूर्णकालिक", wt_part:"अंशकालिक", wt_contract:"अनुबंध", wt_daily:"दैनिक मजदूरी", exp_fresher:"फ्रेशर",
    btn_create:"खाता बनाएं", forgot_h:"पासवर्ड रीसेट", forgot_sub:"OTP प्राप्त करने के लिए अपना पंजीकृत ईमेल दर्ज करें",
    btn_send_otp:"OTP भेजें", lbl_otp:"6-अंकीय OTP दर्ज करें", lbl_newpass:"नया पासवर्ड", btn_reset:"पासवर्ड रीसेट",
    back_login:"लॉगिन पर वापस जाएं", change_role:"भूमिका बदलें", resend_otp:"OTP फिर से भेजें", change_email:"ईमेल बदलें",
    welcome_prefix:"स्वागत है,", menu_dashboard:"डैशबोर्ड", menu_find_jobs:"नौकरियां खोजें", menu_applications:"आवेदन",
    menu_saved:"सहेजी गई नौकरियां", menu_offers:"नौकरी ऑफर", menu_payments:"भुगतान", menu_messages:"संदेश",
    menu_skill_test:"कौशल परीक्षा", menu_wage_estimator:"मजदूरी अनुमानक", menu_referrals:"रेफरल", menu_account:"खाता",
    menu_logout:"लॉगआउट", menu_post_job:"नौकरी पोस्ट करें", menu_my_jobs:"मेरी नौकरी पोस्ट", menu_client_requests:"क्लाइंट अनुरोध",
    menu_accepted_workers:"पुष्ट श्रमिक", menu_overview:"सारांश", menu_reports:"दुरुपयोग रिपोर्ट",
    menu_audit:"ऑडिट ट्रेल", menu_benchmark:"रैंकिंग बेंचमार्क",
    stat_available:"उपलब्ध नौकरियां", stat_nearby:"पास में ≤ 5 किमी", stat_applied:"आवेदित", stat_pending:"लंबित",
    stat_accepted:"पुष्ट", stat_checked_in:"चेक-इन", stat_total_paid:"कुल भुगतान", stat_rejected:"अस्वीकृत",
    stat_saved:"सहेजी गई नौकरियां", stat_active_jobs:"सक्रिय नौकरियां", stat_pending_review:"समीक्षा लंबित",
    stat_total_users:"कुल उपयोगकर्ता", stat_employers:"नियोक्ता", stat_open_reports:"खुली रिपोर्ट", stat_audit_events:"ऑडिट घटनाएं",
    rec_jobs_ai:"अनुशंसित नौकरियां (AI मैच)", view_all:"सभी देखें", recent_activity:"हाल की गतिविधि",
    trust_score:"विश्वास स्कोर", profile_completion:"प्रोफाइल पूर्णता", complete_profile:"प्रोफाइल पूरा करें",
    smart_matches:"स्मार्ट मैच", notifications:"सूचनाएं", btn_search:"खोजें", btn_browse_all:"सभी देखें",
    btn_voice_search:"आवाज़ से खोजें", btn_voice_register:"बोलकर पंजीकरण करें (वॉइस)",
    btn_nearby_filter:"पास में ≤ 5 किमी", btn_use_gps:"मेरा GPS उपयोग करें", btn_find:"खोजें", btn_lookup:"खोजें",
    my_applications:"मेरे आवेदन", my_bookings:"मेरी बुकिंग और उपस्थिति", conversations:"बातचीत",
    select_conversation:"बातचीत चुनें", select_contact_msg:"संदेश भेजने के लिए संपर्क चुनें",
    skill_cert_test:"कौशल प्रमाणन परीक्षा", daily_wage_est:"दैनिक मजदूरी अनुमानक",
    wage_sub:"नौकरी की भूमिका और शहर के आधार पर दैनिक मजदूरी का अनुमान लगाएं।",
    wage_sub_mgr:"नई भर्ती के बजट के लिए बाजार मजदूरी का अनुमान लगाएं।",
    lbl_jobrole_plain:"नौकरी की भूमिका", lbl_city_plain:"शहर", btn_estimate_wage:"मजदूरी अनुमान लगाएं",
    wage_range_lbl:"अनुमानित दैनिक मजदूरी", referral_program:"रेफरल प्रोग्राम", your_ref_code:"आपका रेफरल कोड",
    ref_sub:"अपने दोस्तों के साथ कोड साझा करें। उपयोग करने पर 50 अंक पाएं!",
    total_ref_points:"कुल रेफरल अंक", have_ref_code:"क्या आपके पास रेफरल कोड है?", btn_apply:"लागू करें",
    account_settings:"खाता सेटिंग्स", lbl_fullname_plain:"पूरा नाम", lbl_mobile_plain:"मोबाइल नंबर",
    lbl_jobroles_csv:"नौकरी की भूमिकाएं (कॉमा से अलग)", lbl_worktype_plain:"कार्य प्रकार", lbl_experience_plain:"अनुभव",
    lbl_state_plain:"राज्य", lbl_district_plain:"जिला", lbl_education_plain:"शिक्षा",
    lbl_village:"गांव / इलाका", lbl_pincode:"पिनकोड (जब GPS बंद हो)",
    lbl_live_location:"लाइव लोकेशन (5 किमी पास की नौकरी अलर्ट के लिए)", lbl_default_coords:"डिफ़ॉल्ट साइट निर्देशांक",
    lbl_site_coords:"साइट GPS निर्देशांक (पास के श्रमिकों को अलर्ट)", lbl_lat:"अक्षांश (Latitude)", lbl_lng:"देशांतर (Longitude)",
    lbl_wage_amount:"मजदूरी राशि (₹) *", lbl_wage_unit:"मजदूरी इकाई *", lbl_site_location:"कार्य स्थल / पता / लैंडमार्क *",
    unit_day:"प्रति दिन", unit_hour:"प्रति घंटा", unit_job:"प्रति काम (निश्चित)",
    voice_note_title:"श्रमिकों के लिए वॉइस नोट (वैकल्पिक, अधिकतम 60 सेकंड)",
    voice_note_hint:"तेलुगु, हिंदी या अंग्रेजी में काम का विवरण बोलें ताकि सुनने वाले श्रमिक सुन सकें।",
    btn_record:"वॉइस नोट रिकॉर्ड करें", btn_stop:"रोकें", btn_clear:"साफ करें",
    notify_nearby_lbl:"5 किमी के भीतर श्रमिकों को सूचित करें", notify_nearby_sub:"(पोस्ट करते समय पास के श्रमिकों को अलर्ट करने के लिए टिक करें)",
    save_profile:"प्रोफाइल सहेजें", btn_verify_otp:"खाता सत्यापित करें (OTP)",
    switch_to_manager:"मैनेजर पर स्विच करें", switch_to_worker:"वर्कर पर स्विच करें",
    post_new_job:"नई नौकरी पोस्ट करें", post_new_job_short:"नई नौकरी पोस्ट", lbl_job_title:"नौकरी का शीर्षक (वैकल्पिक)",
    lbl_exp_needed:"आवश्यक अनुभव", post_job:"नौकरी पोस्ट करें",
    btn_view_benchmark:"30-केस रैंकिंग बेंचमार्क देखें", btn_refresh:"रिफ्रेश",
    menu_worker_details:"श्रमिक विवरण", wd_page_title:"श्रमिक विवरण और रैंकिंग",
    wd_select_job:"रैंकिंग के लिए नौकरी चुनें", wd_formula_lbl:"रैंकिंग सूत्र:",
    wd_min_wage_title:"न्यूनतम मजदूरी जांच", wd_check_wage_btn:"न्यूनतम मजदूरी जांचें",
    wd_ranked_list_title:"रैंक किए गए श्रमिक (शीर्ष 3 कारण)",
    wd_top3_title:"शीर्ष 3 अनुशंसित श्रमिक",
    admin_heading:"एडमिन सुरक्षा और ऑडिट,", admin_users_title:"पंजीकृत उपयोगकर्ता (फोन मास्क किए गए)",
    admin_reports_title:"दुरुपयोग और सुरक्षा रिपोर्ट", admin_audit_title:"सुरक्षा ऑडिट ट्रेल",
    admin_benchmark_title:"30-केस रैंकिंग बेंचमार्क",
    admin_menu_users:"उपयोगकर्ता और भूमिकाएं", admin_health_title:"प्लेटफॉर्म स्वास्थ्य और सत्यापन",
    admin_quick_actions:"त्वरित कार्य", admin_recent_audit:"हाल की सुरक्षा घटनाएं",
    accepted_title:"पुष्ट श्रमिक — कॉल, उपस्थिति और भुगतान",
    voice_on:"आवाज़ चालू", voice_off:"आवाज़ बंद", btn_guide:"गाइड", btn_listen:"सुनें",
    ph_search_jobs:"भूमिका, शहर या जिले से खोजें...", ph_chat:"संदेश लिखें...",
    ph_ref_code:"रेफरल कोड दर्ज करें", ph_site_location:"उदा: बस स्टैंड के पास, ब्रॉडीपेट 4वीं लेन",
    ph_village:"उदा: ब्रॉडीपेट", footer_copy:"© 2026 WorkConnect. सर्वाधिकार सुरक्षित।",
    skip_to_main:"मुख्य सामग्री पर जाएं",
    onb_title:"त्वरित गाइड", onb_step_of:"चरण {cur} / {total}",
    onb_prev:"पीछे", onb_next:"आगे", onb_skip:"छोड़ें", onb_finish:"ऐप शुरू करें", onb_read:"पढ़कर सुनाएं",
    onb1_t:"1. भाषा और आवाज़ चुनें", onb1_d:"ऊपर EN / తె / हि बटन से भाषा बदलें। महत्वपूर्ण अलर्ट सुनने के लिए आवाज़ चालू रखें।",
    onb2_t:"2. अपनी प्रोफाइल पूरी करें", onb2_d:"अपनी भूमिका, गांव या पिनकोड जोड़ें या GPS दबाएं ताकि 5 किमी के अंदर काम मिल सके।",
    onb3_t:"3. पास की नौकरियां खोजें और सुनें", onb3_d:"नौकरियां खोजें या पास में ≤ 5 किमी दबाएं। वॉइस खोज करें और सुनें बटन से मजदूरी सुनें।",
    onb4_t:"4. आवेदन करें और सुरक्षित बात करें", onb4_d:"नौकरी पर आवेदन करें। पुष्टि के बाद मास्क कॉल और इन-ऐप चैट खुलेगी।",
    onb5_t:"5. उपस्थिति (OTP/QR) और भुगतान", onb5_d:"साइट पर 6-अंकीय OTP या QR कोड से उपस्थिति दर्ज करें। काम के बाद भुगतान रसीद देखें।",
    onb_m1_t:"1. भाषा और आवाज़ चुनें", onb_m1_d:"किसी भी समय अंग्रेजी, तेलुगु या हिंदी चुनें। अलर्ट सुनने के लिए आवाज़ चालू करें।",
    onb_m2_t:"2. जल्दी नौकरी पोस्ट करें", onb_m2_d:"भूमिका, मजदूरी और पता भरें और चाहें तो 60 सेकंड का वॉइस नोट जोड़ें। 5 किमी अलर्ट टिक करें।",
    onb_m3_t:"3. रैंक किए गए श्रमिक देखें", onb_m3_d:"कौशल, दूरी, रेटिंग और विश्वसनीयता के शीर्ष 3 कारणों के साथ श्रमिक देखें।",
    onb_m4_t:"4. पुष्टि करें और सुरक्षित बात करें", onb_m4_d:"श्रमिक की पुष्टि कर निजी नंबर छिपाते हुए मास्क कॉल और चैट करें।",
    onb_m5_t:"5. OTP/QR उपस्थिति और भुगतान", onb_m5_d:"साइट पर 6-अंकीय OTP या QR साझा करें। काम के बाद राशि और तारीख के साथ Paid मार्क करें।"
  }
};

const LANG_TTS_MAP = { en: 'en-IN', te: 'te-IN', hi: 'hi-IN' };
let currentLang = localStorage.getItem('wc_lang') || 'en';
let voiceAutoRead = localStorage.getItem('wc_voice_read') !== 'false';

function t(key, fallback = '') {
  const dict = I18N[currentLang] || I18N.en;
  return dict[key] || I18N.en[key] || fallback || key;
}

function speakText(text, lang = currentLang) {
  const msg = String(text || '').trim();
  if (!msg || !('speechSynthesis' in window)) return false;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(msg);
    u.lang = LANG_TTS_MAP[lang] || 'en-IN';
    u.rate = 0.95;
    window.speechSynthesis.speak(u);
    return true;
  } catch {
    return false;
  }
}

function updateVoiceToggleUI() {
  document.querySelectorAll('.voice-toggle-btn').forEach(btn => {
    btn.classList.toggle('active', voiceAutoRead);
    btn.setAttribute('aria-pressed', String(voiceAutoRead));
    const icon = btn.querySelector('i');
    if (icon) icon.className = voiceAutoRead ? 'fas fa-volume-up' : 'fas fa-volume-mute';
    const lbl = btn.querySelector('span');
    if (lbl) lbl.textContent = voiceAutoRead ? t('voice_on', 'Voice On') : t('voice_off', 'Voice Off');
  });
}

function toggleVoiceRead() {
  voiceAutoRead = !voiceAutoRead;
  localStorage.setItem('wc_voice_read', String(voiceAutoRead));
  updateVoiceToggleUI();
  if (voiceAutoRead) {
    speakText(t('voice_on', 'Voice alerts turned on'), currentLang);
  } else if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
}

function applyLanguage(lang) {
  currentLang = I18N[lang] ? lang : 'en';
  localStorage.setItem('wc_lang', currentLang);
  const dict = I18N[currentLang] || I18N.en;
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.textContent = dict[key];
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    const key = el.getAttribute('data-i18n-placeholder');
    if (dict[key]) el.setAttribute('placeholder', dict[key]);
  });
  document.querySelectorAll('[data-i18n-aria-label]').forEach(el => {
    const key = el.getAttribute('data-i18n-aria-label');
    if (dict[key]) el.setAttribute('aria-label', dict[key]);
  });
  const label = document.getElementById('currentLangLabel');
  if (label) label.textContent = currentLang === 'en' ? 'EN' : currentLang === 'te' ? 'తె' : 'हि';
  document.documentElement.lang = currentLang;
  document.body.classList.remove('lang-te', 'lang-hi');
  if (currentLang === 'te') document.body.classList.add('lang-te');
  if (currentLang === 'hi') document.body.classList.add('lang-hi');
  updateVoiceToggleUI();
  if (document.getElementById('onboardingModal')) renderOnboardingModal();
}

function setLanguage(lang) {
  applyLanguage(lang);
  document.getElementById('langMenu')?.classList.remove('open');
  apiRequest('POST', '/prefs', { lang }).catch(() => {});
  if (voiceAutoRead) {
    const msg = lang === 'te' ? 'భాష తెలుగులోకి మార్చబడింది' : lang === 'hi' ? 'भाषा हिन्दी में बदल दी गई है' : 'Language switched to English';
    speakText(msg, lang);
  }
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
  const tEl = document.getElementById('toast');
  if (!tEl) return;
  tEl.textContent = msg;
  tEl.className = 'toast ' + type;
  tEl.setAttribute('role', type === 'error' ? 'alert' : 'status');
  tEl.setAttribute('aria-live', type === 'error' ? 'assertive' : 'polite');
  if (voiceAutoRead && msg) {
    speakText(msg, currentLang);
  }
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => tEl.classList.add('hidden'), 3600);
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

  const village = (document.getElementById('w_village')?.value || '').trim();
  const pincode = (document.getElementById('w_pincode')?.value || '').trim();

  if (!name || !mobile || !email || !password || !jobRole || !workType || !experience || !state || !district || !timing) {
    return toast('Please fill all required fields', 'error');
  }
  if (password.length < 4) return toast('Password must be at least 4 characters', 'error');

  try {
    const res = await apiRequest('POST', '/auth/register', {
      profession: 'worker', name, mobile, email, password, jobRole, workType, experience, state, district, timing, village, pincode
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
      profession: selectedProf === 'admin' ? 'admin' : 'manager', name, mobile, email, password, state, district, city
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
    if (res.token) localStorage.setItem('wc_token', res.token);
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
  const role = (user.role || user.profession || 'worker').toLowerCase();
  if (role === 'admin') window.location.href = 'admin-dashboard.html';
  else if (role === 'employer' || role === 'manager') window.location.href = 'manager-dashboard.html';
  else window.location.href = 'worker-dashboard.html';
}
function logout() {
  const isAdminPage = document.body.classList.contains('admin-theme');
  localStorage.removeItem('wc_currentUser');
  localStorage.removeItem('wc_token');
  window.location.href = isAdminPage ? 'admin-login.html' : 'index.html';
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
function formatMoney(amount) {
  const n = Number(amount || 0);
  if (!Number.isFinite(n)) return '₹0';
  return '₹' + (Number.isInteger(n) ? n.toLocaleString('en-IN') : n.toFixed(2));
}
function formatStartTime(val) {
  if (!val) return 'Flexible';
  const d = new Date(val);
  if (!Number.isNaN(d.getTime()) && String(val).includes('T')) {
    return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  }
  return String(val);
}
function formatTimestamp(ts) {
  if (!ts) return '-';
  return new Date(Number(ts)).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}
function todayIsoDate() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}
function defaultNextHourLocal() {
  const d = new Date(Date.now() + 3600000);
  d.setMinutes(0, 0, 0);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  const hh = String(d.getHours()).padStart(2, '0');
  return `${y}-${m}-${day}T${hh}:00`;
}
function formatMethodLabel(m) {
  if (m === 'upi') return 'UPI';
  if (m === 'cash') return 'Cash';
  if (m === 'bank_transfer') return 'Bank Transfer';
  return (m || '-').toUpperCase();
}
function toggleSidebar() { document.querySelector('.sidebar')?.classList.toggle('open'); }
function setText(id, val) { const el = document.getElementById(id); if (el) el.textContent = val; }
function renderTo(ids, html) { ids.forEach(id => { const el = document.getElementById(id); if (el) el.innerHTML = html; }); }

async function loadAppConfig() {
  try {
    const cfg = await apiRequest('GET', '/config');
    if (cfg && cfg.cityCoords) STATE.cityCoords = cfg.cityCoords;
  } catch { /* ignore if offline */ }
}

function prefillCityCoords(cityId, distId, latId, lngId, statusId) {
  const city = (document.getElementById(cityId)?.value || '').trim().toLowerCase();
  const dist = (document.getElementById(distId)?.value || '').trim().toLowerCase();
  const coords = STATE.cityCoords[city] || STATE.cityCoords[dist];
  const latEl = document.getElementById(latId);
  const lngEl = document.getElementById(lngId);
  const stEl = document.getElementById(statusId);
  if (coords && latEl && lngEl) {
    latEl.value = Number(coords[0]).toFixed(6);
    lngEl.value = Number(coords[1]).toFixed(6);
    if (stEl) stEl.textContent = `Auto-filled center coordinates for "${city || dist}" (${latEl.value}, ${lngEl.value}). Click "Use My GPS" for exact site pin.`;
  }
}

function captureGpsInto(latId, lngId, statusId) {
  const stEl = document.getElementById(statusId);
  if (!navigator.geolocation) {
    if (stEl) stEl.textContent = 'GPS geolocation is not supported in this browser. Enter coordinates or city manually.';
    return toast('Geolocation not supported', 'error');
  }
  if (stEl) stEl.textContent = 'Fetching live GPS location...';
  navigator.geolocation.getCurrentPosition(
    pos => {
      const lat = pos.coords.latitude.toFixed(6);
      const lng = pos.coords.longitude.toFixed(6);
      const latEl = document.getElementById(latId);
      const lngEl = document.getElementById(lngId);
      if (latEl) latEl.value = lat;
      if (lngEl) lngEl.value = lng;
      if (stEl) stEl.textContent = `GPS locked: ${lat}, ${lng} (±${Math.round(pos.coords.accuracy)} m).`;
      toast('GPS location captured!', 'success');
    },
    err => {
      if (stEl) stEl.textContent = `Could not get GPS (${err.message}). Using city center or manual lat/lng instead.`;
      toast('Location permission denied or unavailable', 'error');
    },
    { enableHighAccuracy: true, timeout: 8000 }
  );
}

function getOptionalDeviceCoords() {
  return new Promise(resolve => {
    if (!navigator.geolocation) return resolve({});
    navigator.geolocation.getCurrentPosition(
      pos => resolve({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
      () => resolve({}),
      { enableHighAccuracy: true, timeout: 3000 }
    );
  });
}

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
    : matches.slice(0, 3).map(j => {
      const dist = typeof j.distanceKm === 'number' ? `${j.distanceKm.toFixed(1)} km · ` : '';
      const wage = j.wageDisplay ? ` · ${escapeHtml(j.wageDisplay)}` : '';
      return `
      <div class="list-item">
        <div class="item-icon"><i class="fas ${j.isNearby ? 'fa-location-arrow' : 'fa-star'}"></i></div>
        <div class="item-info"><h4>${escapeHtml(j.title)}</h4><p>${dist}${j.matchScore ?? 0}% match${wage}</p></div>
        <button class="btn-sm primary" onclick="applyJob(${j.id}, true)"><i class="fas fa-paper-plane"></i> Apply</button>
      </div>`;
    }).join('');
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
    STATE.payments = data.payments || [];
    STATE.paymentSummary = data.paymentSummary || {};
    STATE.callLogs = data.callLogs || [];

    document.getElementById('workerName').textContent = data.user.name.split(' ')[0];
    document.getElementById('workerAvatar').textContent = data.user.name.charAt(0).toUpperCase();
    refreshWorkerStats();
    renderWorkerJobs(query);
    loadWorkerApplications();
    loadSavedJobs();
    loadOffers();
    renderPaymentsSection('workerPaymentsList', 'workerPaymentSummary', false);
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
  await loadAppConfig();
  populateWageSelectors();
  await syncWorkerDashboard();
  loadWorkerProfile();
}

function refreshWorkerStats() {
  const s = STATE.stats || {};
  setText('statAvailable', s.available ?? 0);
  setText('statNearby', s.nearbyJobs ?? 0);
  setText('statApplied', s.applied ?? 0);
  setText('statPending', s.pending ?? 0);
  setText('statAccepted', s.accepted ?? 0);
  setText('statTotalPaid', formatMoney(s.totalPaid ?? 0));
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

function toggleNearbyOnly() {
  STATE.nearbyOnly = !STATE.nearbyOnly;
  document.getElementById('btnNearbyFilter')?.classList.toggle('active-filter', STATE.nearbyOnly);
  const q = document.getElementById('jobSearch')?.value || '';
  renderWorkerJobs(q);
}

function renderWorkerJobs(filter = '') {
  const user = getCurrentUser(); if (!user) return;
  const f = (filter === '__all__' ? '' : (filter || '')).trim().toLowerCase();
  const appliedMap = {};
  (STATE.applications || []).forEach(a => { appliedMap[a.jobId] = a; });

  const banner = document.getElementById('workerLocationBanner');
  if (banner) {
    const src = user.locationSource || 'none';
    if (src === 'exact') {
      banner.style.display = 'flex';
      banner.innerHTML = `<span><i class="fas fa-location-dot" style="color:var(--success);"></i> Showing distances from your saved GPS pin (${Number(user.latitude).toFixed(4)}, ${Number(user.longitude).toFixed(4)}).</span><button type="button" class="btn-sm ghost" onclick="switchSection('account')">Update GPS</button>`;
    } else if (src === 'city_center') {
      banner.style.display = 'flex';
      banner.innerHTML = `<span><i class="fas fa-map-pin" style="color:var(--worker-primary);"></i> Showing distances from <b>${escapeHtml(user.city || user.district)}</b> center. Save your exact GPS pin for accurate 5 km alerts.</span><button type="button" class="btn-sm ghost" onclick="switchSection('account')">Set Live GPS</button>`;
    } else {
      banner.style.display = 'flex';
      banner.innerHTML = `<span><i class="fas fa-triangle-exclamation" style="color:var(--warning);"></i> Set your city or GPS coordinates in Account Settings to receive 5 km nearby job alerts.</span><button type="button" class="btn-sm primary" onclick="switchSection('account')">Set Location</button>`;
    }
  }

  const filtered = (STATE.jobs || []).filter(j => {
    if (STATE.nearbyOnly && !j.isNearby) return false;
    if (!f) return true;
    return (j.title || '').toLowerCase().includes(f) ||
           (j.role || '').toLowerCase().includes(f) ||
           (j.location || '').toLowerCase().includes(f) ||
           (j.city || '').toLowerCase().includes(f) ||
           (j.district || '').toLowerCase().includes(f) ||
           (j.state || '').toLowerCase().includes(f) ||
           (j.manager || '').toLowerCase().includes(f);
  });

  const html = filtered.length === 0
    ? `<div class="empty-state"><i class="fas fa-briefcase"></i><p>${STATE.nearbyOnly ? 'No active jobs within 5 km of your location yet.' : f ? 'No jobs match your search.' : 'No jobs posted by managers yet.'}</p>${(f || STATE.nearbyOnly) ? `<br><button class="btn-sm ghost" onclick="STATE.nearbyOnly=false; document.getElementById('btnNearbyFilter')?.classList.remove('active-filter'); document.getElementById('jobSearch') && (document.getElementById('jobSearch').value=''); loadWorkerJobs('')">Show All Jobs</button>` : ''}</div>`
    : filtered.map(j => {
        const score = calculateMatchScore(user, j);
        const badgeClass = getMatchBadgeClass(score);
        const badgeIcon = getMatchBadgeIcon(score);
        const existingApp = appliedMap[j.id];
        const distBadge = typeof j.distanceKm === 'number'
          ? (j.isNearby
              ? `<span class="nearby-badge"><i class="fas fa-location-arrow"></i> ${j.distanceKm.toFixed(1)} km · Nearby</span>`
              : `<span class="distance-badge"><i class="fas fa-route"></i> ${j.distanceKm.toFixed(1)} km away</span>`)
          : '';
        const actionBtn = existingApp
          ? (existingApp.status === 'accepted'
              ? `<button class="btn-sm primary" onclick="applyJob(${j.id})"><i class="fas fa-paper-plane"></i> Apply</button>`
              : `<button class="btn-sm success" onclick="switchSection('applications')"><i class="fas fa-check-circle"></i> ${existingApp.status === 'rejected' ? 'Declined' : 'Accepted · Pending'}</button>`)
          : `<button class="btn-sm primary" onclick="applyJob(${j.id})"><i class="fas fa-paper-plane"></i> Apply</button>`;
        const saved = (STATE.savedJobIds || []).includes(j.id);
        return `
      <div class="job-card" onclick="viewJobDetails(${j.id})">
        <div class="job-header">
          <div>
            <h4>${escapeHtml(j.title)}</h4>
            <p class="company"><i class="fas fa-user-tie"></i> ${escapeHtml(j.manager)} · <i class="fas fa-map-marker-alt"></i> ${escapeHtml(j.location || j.city)}</p>
          </div>
          <div style="display:flex;flex-direction:column;gap:6px;align-items:flex-end;">
            ${j.wageDisplay ? `<span class="wage-pill">${escapeHtml(j.wageDisplay)}</span>` : `<span class="status-badge pending">${escapeHtml(j.workType)}</span>`}
            ${distBadge || `<span class="match-badge ${badgeClass}"><i class="fas ${badgeIcon}"></i> ${score}% Match</span>`}
          </div>
        </div>
        <div class="job-tags">
          <span class="job-tag"><i class="fas fa-tools"></i> ${escapeHtml(j.role)}</span>
          <span class="job-tag"><i class="fas fa-calendar-check"></i> ${escapeHtml(formatStartTime(j.startTime || j.timing))}</span>
          <span class="job-tag"><i class="fas fa-users"></i> ${j.workers} needed</span>
          ${j.belowMinWage ? `<span class="low-wage-pill"><i class="fas fa-triangle-exclamation"></i> Below Min Wage (₹${escapeHtml(j.minWageAmount)}/${escapeHtml(j.wageUnit)})</span>` : ''}
          <span class="match-badge ${badgeClass}"><i class="fas ${badgeIcon}"></i> ${score}% Match</span>
        </div>
        ${j.hasVoiceNote && j.voiceNoteData ? `<div style="margin:8px 0;" onclick="event.stopPropagation()"><small style="color:var(--worker-secondary);font-weight:600;"><i class="fas fa-volume-high"></i> Employer Voice Note (${j.voiceNoteDurationSec || 0}s)</small><audio controls src="${escapeHtml(j.voiceNoteData)}" style="width:100%;height:34px;margin-top:4px;"></audio></div>` : ''}
        <p style="font-size:13px;color:var(--text-muted);margin-bottom:10px;">${escapeHtml(j.workType)} · ${escapeHtml(j.experience)} · ${escapeHtml(j.city)}, ${escapeHtml(j.district)}</p>
        <div class="job-actions" onclick="event.stopPropagation()">
          ${actionBtn}
          <button class="btn-sm ghost" onclick="speakTeluguAlert(${j.id})" title="Read job aloud in Telugu"><i class="fas fa-volume-up"></i> వినండి (Listen)</button>
          <button class="btn-sm ghost" onclick="triggerIvrAlert(${j.id})" title="Simulated missed-call/IVR alert"><i class="fas fa-phone-volume"></i> IVR Alert</button>
          <button class="btn-sm ghost" onclick="saveJob(${j.id})"><i class="${saved ? 'fas' : 'far'} fa-bookmark"></i> ${saved ? 'Saved' : 'Save'}</button>
          <button class="btn-sm ghost" onclick="openReportModal('${escapeHtml(j.managerEmail).replace(/'/g, "\\'")}', ${j.id}, null)"><i class="fas fa-flag"></i> Report</button>
        </div>
      </div>`;
      }).join('');
  renderTo(['jobList', 'jobListMain'], html);
}

function loadWorkerJobs(filter = '') {
  if (filter === '__all__') {
    STATE.nearbyOnly = false;
    document.getElementById('btnNearbyFilter')?.classList.remove('active-filter');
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
  const existingApp = (STATE.applications || []).find(a => a.jobId === job.id);
  document.getElementById('jobModal')?.remove();
  const modalHTML = `
    <div id="jobModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='jobModal') closeJobDetails()">
      <div class="auth-card glass" style="max-width:550px; animation: slideIn 0.3s cubic-bezier(0.4,0,0.2,1);">
        <button class="close-btn" onclick="closeJobDetails()"><i class="fas fa-times"></i></button>
        <h2 style="margin-bottom:8px;">${escapeHtml(job.title)}</h2>
        <p class="sub" style="margin-bottom:16px;"><i class="fas fa-user-tie"></i> ${escapeHtml(job.manager)} · <i class="fas fa-map-marker-alt"></i> ${escapeHtml(job.location || job.city)}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:15px;">
          ${job.wageDisplay ? `<span class="wage-pill">${escapeHtml(job.wageDisplay)}</span>` : ''}
          ${typeof job.distanceKm === 'number' ? `<span class="${job.isNearby ? 'nearby-badge' : 'distance-badge'}"><i class="fas fa-location-arrow"></i> ${job.distanceKm.toFixed(1)} km away</span>` : ''}
          <span class="match-badge ${getMatchBadgeClass(score)}"><i class="fas ${getMatchBadgeIcon(score)}"></i> ${score}% Match</span>
        </div>
        <div style="background:#fffaf5; border:1px solid var(--border); border-radius:12px; padding:15px; margin-bottom:20px;">
          <div class="job-detail-row"><span>Skill / Role</span><span>${escapeHtml(job.role)}</span></div>
          <div class="job-detail-row"><span>Site Location</span><span>${escapeHtml(job.location || job.city)}</span></div>
          <div class="job-detail-row"><span>Wage</span><span>${escapeHtml(job.wageDisplay || 'Discuss on confirm')}</span></div>
          <div class="job-detail-row"><span>Start Time</span><span>${escapeHtml(formatStartTime(job.startTime || job.timing))}</span></div>
          <div class="job-detail-row"><span>Work Type</span><span>${escapeHtml(job.workType)}</span></div>
          <div class="job-detail-row"><span>Workers Required</span><span>${job.workers}</span></div>
          <div class="job-detail-row"><span>Experience Needed</span><span>${escapeHtml(job.experience)}</span></div>
          <div class="job-detail-row"><span>Contact Privacy</span><span><i class="fas fa-shield-alt" style="color:var(--success);"></i> Masked call &amp; chat after confirm</span></div>
        </div>
        <div style="display:flex;gap:10px;margin-top:10px;">
          ${existingApp ? `<button class="btn-primary full" onclick="closeJobDetails(); switchSection('applications');"><i class="fas fa-clipboard-check"></i> View Booking</button>` : `<button class="btn-primary full" onclick="applyJob(${job.id}); closeJobDetails();"><i class="fas fa-paper-plane"></i> Apply</button>`}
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

async function acceptJob(jobId) {
  return applyJob(jobId, true);
}

async function applyJob(jobId, quick = false) {
  const user = getCurrentUser(); if (!user) return;
  const existingApp = (STATE.applications || []).find(a => a.jobId === jobId);
  if (existingApp) {
    if (existingApp.status === 'accepted') {
      toast(`Already confirmed for "${existingApp.jobTitle}" — opening booking.`, 'success');
      switchSection('applications');
      return;
    }
    if (existingApp.status === 'pending') {
      toast(`Already applied for "${existingApp.jobTitle}" — waiting for employer confirmation.`, 'info');
      switchSection('applications');
      return;
    }
  }
  try {
    const res = await apiRequest('POST', '/applications', { jobId, workerEmail: user.email, quick });
    toast(res.message || 'Successfully applied! Waiting for employer confirmation.', 'success');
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

function saveAttendanceDraft(appId, val) {
  STATE.attendanceDrafts[appId] = val;
}

function switchCheckinMode(appId, mode) {
  STATE.checkinModes[appId] = mode;
  STATE.attendanceDrafts[appId] = '';
  loadWorkerApplications(true);
}

async function verifyAttendance(appId) {
  const user = getCurrentUser(); if (!user) return;
  const mode = STATE.checkinModes[appId] || 'otp';
  const inputEl = document.getElementById(`attInput_${appId}`);
  const code = (inputEl ? inputEl.value : STATE.attendanceDrafts[appId] || '').trim();
  if (!code) {
    return toast(mode === 'otp' ? 'Enter the 6-digit site OTP from the employer' : 'Scan or paste the site QR token', 'error');
  }
  const coords = await getOptionalDeviceCoords();
  try {
    const res = await apiRequest('POST', '/attendance/verify', {
      appId,
      workerEmail: user.email,
      method: mode,
      code,
      ...coords
    });
    delete STATE.attendanceDrafts[appId];
    toast(res.message || 'Attendance verified!', 'success');
    await syncWorkerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

let activeQrStream = null;
let activeQrTimer = null;

function closeQrScanner() {
  if (activeQrTimer) { clearInterval(activeQrTimer); activeQrTimer = null; }
  if (activeQrStream) { activeQrStream.getTracks().forEach(t => t.stop()); activeQrStream = null; }
  document.getElementById('qrScannerModal')?.remove();
}

async function openQrScanner(appId) {
  closeQrScanner();
  const supported = 'BarcodeDetector' in window && navigator.mediaDevices && navigator.mediaDevices.getUserMedia;
  const modalHTML = `
    <div id="qrScannerModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='qrScannerModal') closeQrScanner()">
      <div class="auth-card glass" style="max-width:460px;">
        <button type="button" class="close-btn" onclick="closeQrScanner()"><i class="fas fa-times"></i></button>
        <h2 style="font-size:20px;margin-bottom:6px;"><i class="fas fa-qrcode"></i> Scan Site QR Code</h2>
        <p class="sub" style="margin-bottom:14px;">Point your camera at the employer's QR code, or paste the token manually below.</p>
        <div id="qrCamArea" style="margin-bottom:12px;">
          ${supported
            ? `<video id="qrVideo" class="qr-scanner-video" autoplay playsinline muted></video><p id="qrCamStatus" class="geo-status">Starting camera...</p>`
            : `<div class="otp-notice">Live camera QR scanning requires Chrome/Edge/Android with BarcodeDetector. You can enter or paste the QR token (e.g., <code>WC-ATT:2:ABCD1234</code>) below.</div>`}
        </div>
        <div class="input-group">
          <label for="qrManualInput">QR Token</label>
          <input type="text" id="qrManualInput" placeholder="WC-ATT:..." value="${escapeHtml(STATE.attendanceDrafts[appId] || '')}">
        </div>
        <button type="button" class="btn-primary full" onclick="submitManualQrFromModal(${appId})"><i class="fas fa-check-circle"></i> Verify QR Attendance</button>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);
  if (!supported) return;
  try {
    const detector = new BarcodeDetector({ formats: ['qr_code'] });
    activeQrStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
    const video = document.getElementById('qrVideo');
    const st = document.getElementById('qrCamStatus');
    if (video) video.srcObject = activeQrStream;
    if (st) st.textContent = 'Scanning for WorkConnect attendance QR...';
    activeQrTimer = setInterval(async () => {
      if (!video || video.readyState < 2) return;
      try {
        const codes = await detector.detect(video);
        if (codes && codes.length > 0) {
          const val = (codes[0].rawValue || '').trim();
          const inp = document.getElementById('qrManualInput');
          if (inp) inp.value = val;
          closeQrScanner();
          STATE.checkinModes[appId] = 'qr';
          STATE.attendanceDrafts[appId] = val;
          loadWorkerApplications(true);
          await verifyAttendance(appId);
        }
      } catch { /* ignore frame decode error */ }
    }, 400);
  } catch (err) {
    const st = document.getElementById('qrCamStatus');
    if (st) st.textContent = `Camera unavailable (${err.message}). Paste the QR token below instead.`;
  }
}

async function submitManualQrFromModal(appId) {
  const val = (document.getElementById('qrManualInput')?.value || '').trim();
  if (!val) return toast('Enter the QR token', 'error');
  closeQrScanner();
  STATE.checkinModes[appId] = 'qr';
  STATE.attendanceDrafts[appId] = val;
  loadWorkerApplications(true);
  await verifyAttendance(appId);
}

function loadWorkerApplications(force = false) {
  const apps = STATE.applications || [];
  const c = document.getElementById('applicationsList'); if (!c) return;
  if (!force && document.activeElement && c.contains(document.activeElement) && document.activeElement.tagName === 'INPUT') {
    return;
  }
  if (apps.length === 0) {
    c.innerHTML = `<div class="empty-state"><i class="fas fa-clipboard-check"></i><p>No applications yet. Open Find Jobs and tap "Apply"!</p></div>`;
    return;
  }
  c.innerHTML = apps.map(a => {
    const statusLabel = a.status === 'accepted' ? 'Confirmed' : a.status === 'rejected' ? 'Declined' : 'Awaiting Employer Confirm';
    const att = a.attendance;
    const pay = a.payment;
    const mode = STATE.checkinModes[a.id] || 'otp';
    const draft = STATE.attendanceDrafts[a.id] || '';
    const distTxt = typeof a.distanceKm === 'number' ? `<span><i class="fas fa-location-arrow"></i> ${a.distanceKm.toFixed(1)} km</span>` : '';
    const wageTxt = a.wageDisplay ? `<span class="wage-pill">${escapeHtml(a.wageDisplay)}</span>` : '';
    const startTxt = a.startTime ? `<span><i class="fas fa-clock"></i> ${escapeHtml(formatStartTime(a.startTime))}</span>` : '';

    if (a.status !== 'accepted') {
      return `
      <div class="booking-card">
        <div class="booking-header">
          <div>
            <h4>${escapeHtml(a.jobTitle)}</h4>
            <div class="booking-sub">
              <span><i class="fas fa-user-tie"></i> ${escapeHtml(a.managerName)}</span>
              ${a.jobLocation ? `<span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(a.jobLocation)}</span>` : ''}
              ${distTxt} ${startTxt}
              <span>${timeAgo(a.date)}</span>
            </div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            ${wageTxt}
            <span class="status-badge ${a.status}">${statusLabel}</span>
          </div>
        </div>
        <p style="font-size:13px;color:var(--text-muted);"><i class="fas fa-lock"></i> ${a.status === 'rejected' ? 'This request was declined by the employer.' : 'Once the employer confirms your acceptance, masked calling, in-app chat, and site OTP/QR check-in will unlock here.'}</p>
      </div>`;
    }

    const attHtml = att && (att.status === 'checked_in' || att.status === 'checked_out')
      ? `<div class="payment-receipt">
           <div style="font-weight:800;"><i class="fas fa-check-circle"></i> ${att.status === 'checked_out' ? 'SHIFT COMPLETED (CHECKED OUT)' : 'CHECKED IN AT SITE'}</div>
           <div>Verified via <b>${escapeHtml((att.method || 'otp').toUpperCase())}</b></div>
           <div>Check-in: ${escapeHtml(formatTimestamp(att.checkInAt))}</div>
           ${att.checkOutAt ? `<div>Check-out: ${escapeHtml(formatTimestamp(att.checkOutAt))}</div>` : ''}
         </div>`
      : att && att.locked
        ? `<div class="otp-notice" style="margin-bottom:0;">Too many failed attempts. Ask the employer at the site to regenerate the OTP / QR code.</div>`
        : `<div class="checkin-tabs">
             <button type="button" class="btn-sm ${mode === 'otp' ? 'primary' : 'ghost'}" onclick="switchCheckinMode(${a.id}, 'otp')">Site OTP</button>
             <button type="button" class="btn-sm ${mode === 'qr' ? 'primary' : 'ghost'}" onclick="switchCheckinMode(${a.id}, 'qr')">Site QR</button>
           </div>
           <div class="input-group" style="margin-bottom:4px;">
             <input type="text" id="attInput_${a.id}" value="${escapeHtml(draft)}" oninput="saveAttendanceDraft(${a.id}, this.value)"
               placeholder="${mode === 'otp' ? 'Enter 6-digit OTP from employer' : 'Paste QR token (WC-ATT:...)'}"
               maxlength="${mode === 'otp' ? '6' : '40'}"
               ${mode === 'otp' ? 'inputmode="numeric"' : ''}>
           </div>
           <div style="display:flex;gap:8px;flex-wrap:wrap;">
             <button type="button" class="btn-sm primary" style="flex:1;" onclick="verifyAttendance(${a.id})"><i class="fas fa-check-circle"></i> Verify Check-In</button>
             ${mode === 'qr' ? `<button type="button" class="btn-sm ghost" onclick="openQrScanner(${a.id})"><i class="fas fa-camera"></i> Scan Camera</button>` : ''}
           </div>
           <small style="color:var(--text-muted);font-size:11px;">Ask the site employer for the OTP or scan their QR code when you arrive.</small>`;

    const payHtml = pay && pay.status === 'paid'
      ? `<div class="payment-receipt">
           <div style="font-weight:800;"><i class="fas fa-circle-check"></i> PAID · Receipt #PAY-${pay.id}</div>
           <div class="amt">${formatMoney(pay.amount)}</div>
           <div>Date: <b>${escapeHtml(pay.paymentDate)}</b> · ${escapeHtml(formatMethodLabel(pay.paymentMethod))}</div>
           ${pay.referenceNote ? `<div>Ref: ${escapeHtml(pay.referenceNote)}</div>` : ''}
         </div>`
      : `<div class="relay-box">
           <div><b>Status:</b> <span class="status-badge pending">Pending Payment</span></div>
           <div style="margin-top:6px;">Agreed Wage: <b>${escapeHtml(a.wageDisplay || (pay ? formatMoney(pay.amount) + '/' + pay.wageUnit : 'Pending amount'))}</b></div>
           <small style="color:var(--text-muted);display:block;margin-top:4px;">Employer will mark this paid with amount and date after work completion.</small>
         </div>`;

    return `
    <div class="booking-card">
      <div class="booking-header">
        <div>
          <h4>${escapeHtml(a.jobTitle)}</h4>
          <div class="booking-sub">
            <span><i class="fas fa-user-tie"></i> ${escapeHtml(a.managerName)}</span>
            ${a.jobLocation ? `<span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(a.jobLocation)}</span>` : ''}
            ${distTxt} ${startTxt}
          </div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          ${wageTxt}
          <span class="status-badge accepted">${statusLabel}</span>
        </div>
      </div>
      <div class="booking-grid">
        <div class="booking-panel">
          <h5><span><i class="fas fa-shield-alt"></i> Contact (Masked)</span><span class="status-badge accepted">Unlocked</span></h5>
          <div class="relay-box">
            <div style="font-size:11px;color:var(--text-muted);">Virtual Relay Bridge</div>
            <div class="relay-num">${escapeHtml(a.maskedNumber || 'Active')}</div>
            <div style="font-size:12px;color:var(--text-muted);">Extension: <b>${escapeHtml(a.callSessionCode || '----')}</b> · Personal numbers hidden</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn-sm primary" style="flex:1;" onclick="initiateMaskedCall(${a.id})"><i class="fas fa-phone-volume"></i> Masked Call</button>
            <button type="button" class="btn-sm ghost" style="flex:1;" onclick="openChatByApp(${a.id})"><i class="fas fa-comment"></i> In-App Chat</button>
          </div>
          ${a.callLogs?.length ? `<small style="color:var(--text-muted);font-size:11px;"><i class="fas fa-history"></i> ${a.callLogs.length} masked call${a.callLogs.length !== 1 ? 's' : ''} logged</small>` : ''}
        </div>
        <div class="booking-panel">
          <h5><span><i class="fas fa-qrcode"></i> Site Attendance</span><span class="status-badge ${escapeHtml((att && att.status) || 'pending')}">${escapeHtml(((att && att.status) || 'pending').replace('_', ' '))}</span></h5>
          ${attHtml}
        </div>
        <div class="booking-panel">
          <h5><span><i class="fas fa-indian-rupee-sign"></i> Payment</span><span class="status-badge ${escapeHtml((pay && pay.status) || 'pending')}">${escapeHtml((pay && pay.status) || 'pending')}</span></h5>
          ${payHtml}
        </div>
      </div>
    </div>`;
  }).join('');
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
  const n = (STATE.notifications || []).slice(0, 6);
  const c = document.getElementById('notificationsList'); if (!c) return;
  const appliedIds = new Set((STATE.applications || []).map(a => a.jobId));
  c.innerHTML = n.length === 0
    ? `<p class="empty-state" style="padding:20px;">No notifications</p>`
    : n.map(x => {
      const icon = x.type === 'job_posted' ? 'fa-location-arrow' : x.type === 'payment' ? 'fa-indian-rupee-sign' : x.type === 'masked_call' ? 'fa-phone-volume' : 'fa-bell';
      const acceptBtn = x.type === 'job_posted' && x.jobId && !appliedIds.has(x.jobId)
        ? `<button type="button" class="btn-sm primary" onclick="acceptJob(${x.jobId})">Accept</button>`
        : '';
      return `<div class="list-item"><div class="item-icon"><i class="fas ${icon}"></i></div><div class="item-info"><h4>${escapeHtml(x.text)}</h4><p>${timeAgo(x.date)}</p></div>${acceptBtn}</div>`;
    }).join('');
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
  const latEl = document.getElementById('acc_lat');
  const lngEl = document.getElementById('acc_lng');
  const stEl = document.getElementById('accGeoStatus');
  if (latEl) latEl.value = user.latitude ?? '';
  if (lngEl) lngEl.value = user.longitude ?? '';
  if (stEl) {
    stEl.textContent = user.locationSource === 'exact'
      ? `Saved exact GPS pin: ${Number(user.latitude).toFixed(4)}, ${Number(user.longitude).toFixed(4)}`
      : user.locationSource === 'city_center'
        ? `Using ${user.city || user.district} city center. Click "Use My GPS" for exact 5 km alerts.`
        : 'No coordinates saved yet.';
  }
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
  const latVal = (document.getElementById('acc_lat')?.value || '').trim();
  const lngVal = (document.getElementById('acc_lng')?.value || '').trim();
  if (latVal !== '' || lngVal !== '') {
    payload.latitude = latVal;
    payload.longitude = lngVal;
  }

  try {
    const res = await apiRequest('PUT', `/users/${encodeURIComponent(user.email)}`, payload);
    setCurrentUser(res.user);
    document.getElementById('workerName').textContent = res.user.name.split(' ')[0];
    document.getElementById('workerAvatar').textContent = res.user.name.charAt(0).toUpperCase();
    toast(res.message || 'Profile updated!', 'success');
    await syncWorkerDashboard();
    loadWorkerProfile();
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

async function initiateMaskedCall(appId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/calls/masked', { appId, callerEmail: user.email });
    const c = res.call || {};
    document.getElementById('maskedCallModal')?.remove();
    const modalHTML = `
      <div id="maskedCallModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='maskedCallModal') document.getElementById('maskedCallModal').remove()">
        <div class="auth-card glass" style="max-width:440px;text-align:center;">
          <button type="button" class="close-btn" onclick="document.getElementById('maskedCallModal').remove()"><i class="fas fa-times"></i></button>
          <div style="width:64px;height:64px;border-radius:50%;background:rgba(16,185,129,0.14);color:var(--success);display:flex;align-items:center;justify-content:center;font-size:26px;margin:0 auto 14px;">
            <i class="fas fa-phone-volume"></i>
          </div>
          <h2 style="font-size:22px;margin-bottom:6px;">Masked Relay Call</h2>
          <p class="sub" style="margin-bottom:16px;">Calling <b>${escapeHtml(c.calleeName || 'Contact')}</b> safely through WorkConnect bridge</p>
          <div class="relay-box" style="margin-bottom:14px;">
            <div style="font-size:11px;color:var(--text-muted);">Bridge Number</div>
            <div class="relay-num" style="font-size:20px;margin:4px 0;">${escapeHtml(c.maskedNumber || '')}</div>
            <div style="font-size:13px;">Extension: <b>${escapeHtml(c.callSessionCode || '')}</b></div>
          </div>
          <p style="font-size:12px;color:var(--text-muted);margin-bottom:18px;">
            <i class="fas fa-shield-alt" style="color:var(--success);"></i> ${escapeHtml(c.note || 'Both personal phone numbers remain hidden.')}
          </p>
          <div style="display:flex;gap:10px;">
            <button type="button" class="btn-outline full" onclick="document.getElementById('maskedCallModal').remove(); openChatByApp(${appId});"><i class="fas fa-comment"></i> Switch to Chat</button>
            <button type="button" class="btn-primary full" onclick="document.getElementById('maskedCallModal').remove()">Done</button>
          </div>
        </div>
      </div>
    `;
    document.body.insertAdjacentHTML('beforeend', modalHTML);
    toast(res.message || 'Masked call initiated!', 'success');
    if (user.profession === 'worker') await syncWorkerDashboard();
    else await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function openChatByApp(appId) {
  const user = getCurrentUser(); if (!user) return;
  const app = (STATE.applications || []).find(a => a.id === appId);
  if (!app) return;
  const peerEmail = user.profession === 'worker' ? app.managerEmail : app.workerEmail;
  const peerName = user.profession === 'worker' ? app.managerName : app.workerName;
  await messageManager(peerEmail, peerName);
}

function renderPaymentsSection(tableId, summaryId, isManager) {
  const summaryEl = document.getElementById(summaryId);
  const s = STATE.paymentSummary || {};
  if (summaryEl) {
    summaryEl.innerHTML = `
      <div class="stat-card"><div class="stat-top"><span class="stat-label">Total Paid</span><i class="fas fa-circle-check stat-icon" style="color:var(--success);"></i></div><div class="stat-value" style="color:var(--success);">${formatMoney(s.totalPaid || 0)}</div></div>
      <div class="stat-card"><div class="stat-top"><span class="stat-label">Total Pending</span><i class="fas fa-clock stat-icon" style="color:var(--warning);"></i></div><div class="stat-value" style="color:var(--warning);">${formatMoney(s.totalPending || 0)}</div></div>
      <div class="stat-card"><div class="stat-top"><span class="stat-label">Paid Receipts</span><i class="fas fa-receipt stat-icon"></i></div><div class="stat-value">${s.paidCount || 0}</div></div>
      <div class="stat-card"><div class="stat-top"><span class="stat-label">Pending Records</span><i class="fas fa-hourglass-half stat-icon"></i></div><div class="stat-value">${s.pendingCount || 0}</div></div>
    `;
  }
  const c = document.getElementById(tableId); if (!c) return;
  const payments = STATE.payments || [];
  if (payments.length === 0) {
    c.innerHTML = `<div class="empty-state"><i class="fas fa-receipt"></i><p>No payment records yet.${isManager ? ' Confirm a worker and mark payment paid after work completes.' : ''}</p></div>`;
    return;
  }
  c.innerHTML = `<table class="data-table"><thead><tr><th>Receipt</th><th>Job</th><th>${isManager ? 'Worker' : 'Employer'}</th><th>Amount</th><th>Date</th><th>Method</th><th>Status</th>${isManager ? '<th>Action</th>' : ''}</tr></thead><tbody>
    ${payments.map(p => `
      <tr>
        <td><b>#PAY-${p.id}</b></td>
        <td>${escapeHtml(p.jobTitle)}</td>
        <td>${escapeHtml(isManager ? p.workerName : p.managerName)}</td>
        <td><b>${formatMoney(p.amount)}</b> <small style="color:var(--text-muted);">/${escapeHtml(p.wageUnit)}</small></td>
        <td>${escapeHtml(p.paymentDate || '-')}</td>
        <td>${escapeHtml(p.paymentMethod ? formatMethodLabel(p.paymentMethod) : '-')}</td>
        <td><span class="status-badge ${escapeHtml(p.status)}">${escapeHtml(p.status)}</span></td>
        ${isManager ? `<td>${p.status === 'paid' ? `<span style="color:var(--success);font-size:12px;font-weight:700;"><i class="fas fa-check"></i> Paid</span>` : `<button type="button" class="btn-sm success" onclick="openMarkPaidModal(${p.appId})">Mark Paid</button>`}</td>` : ''}
      </tr>`).join('')}
  </tbody></table>`;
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
    STATE.payments = data.payments || [];
    STATE.paymentSummary = data.paymentSummary || {};
    STATE.callLogs = data.callLogs || [];

    document.getElementById('managerName').textContent = data.user.name.split(' ')[0];
    document.getElementById('managerAvatar').textContent = data.user.name.charAt(0).toUpperCase();
    refreshManagerStats();
    loadManagerJobs();
    populateWorkerDetailsSelect();
    loadManagerApplications();
    loadAcceptedWorkers();
    renderPaymentsSection('managerPaymentsList', 'managerPaymentSummary', true);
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
  await loadAppConfig();
  populateManagerJobRoleSelect();
  populateWageSelectors();
  await syncManagerDashboard();
  loadManagerProfile();
  if (user.latitude != null && user.longitude != null) {
    const latEl = document.getElementById('jobLat');
    const lngEl = document.getElementById('jobLng');
    if (latEl && !latEl.value) latEl.value = Number(user.latitude).toFixed(6);
    if (lngEl && !lngEl.value) lngEl.value = Number(user.longitude).toFixed(6);
  }
}

function populateManagerJobRoleSelect() {
  const el = document.getElementById('jobRole');
  if (el && el.tagName === 'SELECT') fillSelect(el, JOB_ROLES, '-- Select Skill / Role --');
}

function refreshManagerStats() {
  const s = STATE.stats || {};
  setText('mStatJobs', s.activeJobs ?? 0);
  setText('mStatApplications', s.applications ?? 0);
  setText('mStatPending', s.pending ?? 0);
  setText('mStatAccepted', s.accepted ?? 0);
  setText('mStatCheckedIn', s.checkedIn ?? 0);
  setText('mStatTotalPaid', formatMoney(s.totalPaid ?? 0));
  setText('mStatRejected', s.rejected ?? 0);
}

function renderBroadcastBanner(res) {
  const br = document.getElementById('postJobBroadcastResult');
  if (!br) return;
  const list = (res.nearbyWorkers || []).map(w =>
    `<span class="nearby-badge"><i class="fas fa-bell"></i> ${escapeHtml(w.name)} · ${Number(w.distanceKm).toFixed(1)} km</span>`
  ).join('');
  br.style.display = 'block';
  br.innerHTML = `
    <h4><i class="fas ${res.notifySkipped ? 'fa-circle-check' : 'fa-broadcast-tower'}"></i> ${escapeHtml(res.message)}</h4>
    <div>Skill: <b>${escapeHtml(res.job.role)}</b> · Wage: <b>${escapeHtml(res.job.wageDisplay)}</b> · Timing: <b>${escapeHtml(res.job.timing)}</b>${res.notifySkipped ? '' : ` · Radius: <b>${escapeHtml(res.radiusKm)} km</b>`}</div>
    ${list ? `<div class="broadcast-list">${list}</div>` : (res.notifySkipped ? `<div style="margin-top:6px;font-size:12px;">Check <b>Notify Workers Within 5 km</b> before posting to alert nearby workers.</div>` : '')}
  `;
}

async function postJob() {
  const user = getCurrentUser(); if (!user) return;
  const role = (document.getElementById('jobRole')?.value || '').trim();
  const wageAmount = parseFloat(document.getElementById('jobWageAmount')?.value);
  const wageUnit = document.getElementById('jobWageUnit')?.value || 'day';
  const startTime = (document.getElementById('jobStartTime')?.value || '').trim();
  const notifyRadiusKm = parseFloat(document.getElementById('jobRadius')?.value) || 5;
  const location = (document.getElementById('jobLocation')?.value || '').trim();
  const title = (document.getElementById('jobTitle')?.value || '').trim() || (role && location ? `${role} needed at ${location}` : '');
  const city = (document.getElementById('jobCity')?.value || user.city || location).trim();
  const district = (document.getElementById('jobDistrict')?.value || user.district || city).trim();
  const latitude = (document.getElementById('jobLat')?.value || '').trim();
  const longitude = (document.getElementById('jobLng')?.value || '').trim();
  const workers = parseInt(document.getElementById('jobWorkers')?.value, 10) || 1;
  const timing = document.getElementById('jobTiming')?.value || 'Flexible';
  const experience = document.getElementById('jobExperience')?.value || 'Fresher';
  const education = document.getElementById('jobEducation')?.value || 'Any';
  const workType = document.getElementById('jobWorkType')?.value || 'Daily Wage';
  const notifyNearby = Boolean(document.getElementById('notifyNearbyCheck')?.checked);

  if (!role || !location || !wageAmount || wageAmount <= 0) {
    return toast('Please select Job Role and enter Site Location and Wage (>0)', 'error');
  }

  try {
    const res = await apiRequest('POST', '/jobs', {
      title, role, workers,
      location,
      city,
      district,
      wageAmount, wageUnit, startTime: startTime || timing, notifyRadiusKm, notifyNearby,
      latitude: latitude === '' ? null : latitude,
      longitude: longitude === '' ? null : longitude,
      timing, experience, education, workType,
      voiceNoteData: pendingVoiceNote.data || '',
      voiceNoteMime: pendingVoiceNote.mime || '',
      voiceNoteDurationSec: pendingVoiceNote.durationSec || 0,
      manager: user.name, managerEmail: user.email, state: user.state
    });
    if (res.job?.id) STATE.lastPostedJobId = res.job.id;
    toast(res.message || 'Job posted successfully!', 'success');
    renderBroadcastBanner(res);
    clearJobVoiceNote();
    ['jobRole', 'jobWageAmount', 'jobLocation'].forEach(id => { const el = document.getElementById(id); if (el) el.value = ''; });
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function loadManagerJobs() {
  const jobs = STATE.jobs || [];
  const html = jobs.length === 0
    ? `<div class="empty-state"><i class="fas fa-briefcase"></i><p>No jobs posted yet</p></div>`
    : jobs.map(j => `<div class="job-card"><div class="job-header"><div><h4>${escapeHtml(j.title)}</h4><p class="company">${escapeHtml(j.role)} · ${escapeHtml(j.location || j.city)} · ${j.workers} needed</p></div><div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">${j.wageDisplay ? `<span class="wage-pill">${escapeHtml(j.wageDisplay)}</span>` : ''}${j.belowMinWage ? `<span class="low-wage-pill"><i class="fas fa-triangle-exclamation"></i> Low Wage</span>` : ''}<span class="status-badge ${j.status === 'active' ? 'accepted' : 'rejected'}">${j.status}</span></div></div><div class="job-tags"><span class="job-tag"><i class="fas fa-calendar-check"></i> ${escapeHtml(formatStartTime(j.startTime || j.timing))}</span><span class="job-tag"><i class="fas fa-bell"></i> ${j.notifiedWorkersCount || 0} notified ≤ ${j.notifyRadiusKm || 5} km</span>${j.hasVoiceNote ? `<span class="job-tag"><i class="fas fa-microphone"></i> ${j.voiceNoteDurationSec}s Voice Note</span>` : ''}<span class="job-tag">${escapeHtml(j.workType)}</span></div><div class="job-actions"><button class="btn-sm primary" onclick="switchSection('worker-details'); loadWorkerDetailsPage(${j.id});"><i class="fas fa-ranking-star"></i> Worker Details &amp; Rank</button><button class="btn-sm ghost" onclick="editJob(${j.id})"><i class="fas fa-edit"></i> Edit</button><button class="btn-sm danger" onclick="deleteJob(${j.id})"><i class="fas fa-trash"></i> Delete</button></div></div>`).join('');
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
    ? `<div class="empty-state"><i class="fas fa-users"></i><p>No worker acceptances yet</p></div>`
    : `<table class="data-table"><thead><tr><th>Worker</th><th>Trust</th><th>Job</th><th>Distance</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      ${apps.map(a => {
        const ts = a.workerTrustScore ?? a.workerProfile?.trustScore ?? 0;
        const tb = getTrustBadge(ts);
        const safeEmail = (a.workerEmail || '').replace(/'/g, "\\'");
        const dist = typeof a.distanceKm === 'number' ? `${a.distanceKm.toFixed(1)} km` : '-';
        const stLabel = a.status === 'accepted' ? 'Confirmed' : a.status === 'rejected' ? 'Declined' : 'Needs Confirm';
        return `<tr>
          <td><button type="button" class="client-link" onclick="viewWorker('${safeEmail}', ${a.id})" title="View worker details">${escapeHtml(a.workerName)} <i class="fas fa-external-link-alt" style="font-size:10px;opacity:0.7;"></i></button></td>
          <td><span class="trust-mini ${tb.color}">${ts}</span></td>
          <td>${escapeHtml(a.jobTitle)}${a.wageDisplay ? `<br><small style="color:#047857;font-weight:700;">${escapeHtml(a.wageDisplay)}</small>` : ''}</td>
          <td>${escapeHtml(dist)}</td>
          <td><span class="status-badge ${a.status}">${stLabel}</span></td>
          <td>${a.status === 'pending'
            ? `<button class="btn-sm success" onclick="respondApplication(${a.id},'confirmed')"><i class="fas fa-check"></i> Confirm</button> <button class="btn-sm danger" onclick="respondApplication(${a.id},'rejected')">Decline</button>`
            : a.status === 'accepted'
              ? `<button class="btn-sm primary" onclick="switchSection('accepted')"><i class="fas fa-qrcode"></i> Manage</button>`
              : `<span style="color:var(--text-muted);font-size:12px;">Declined</span>`}</td>
        </tr>`;
      }).join('')}
    </tbody></table>`;
}

async function respondApplication(id, status) {
  const user = getCurrentUser();
  try {
    const res = await apiRequest('PATCH', `/applications/${id}`, { status, managerEmail: user?.email || '' });
    toast(res.message || `Booking ${status}`, status === 'accepted' || status === 'confirmed' ? 'success' : 'info');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function regenerateAttendance(appId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', `/attendance/${appId}/regenerate`, { managerEmail: user.email });
    toast(res.message || 'New OTP & QR generated!', 'success');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function checkoutAttendance(appId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', `/attendance/${appId}/checkout`, { managerEmail: user.email });
    toast(res.message || 'Marked checked out', 'success');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

function openMarkPaidModal(appId) {
  const app = (STATE.applications || []).find(a => a.id === appId);
  if (!app) return;
  const defaultAmt = app.payment?.amount || app.wageAmount || '';
  const attStatus = app.attendance?.status || 'pending';
  document.getElementById('markPaidModal')?.remove();
  const modalHTML = `
    <div id="markPaidModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='markPaidModal') document.getElementById('markPaidModal').remove()">
      <div class="auth-card glass" style="max-width:460px;">
        <button type="button" class="close-btn" onclick="document.getElementById('markPaidModal').remove()"><i class="fas fa-times"></i></button>
        <h2 style="font-size:22px;margin-bottom:6px;"><i class="fas fa-indian-rupee-sign"></i> Mark Payment Paid</h2>
        <p class="sub" style="margin-bottom:14px;">${escapeHtml(app.workerName)} · ${escapeHtml(app.jobTitle)}</p>
        ${attStatus === 'pending' ? `<div class="otp-notice">Note: Site OTP/QR attendance is still pending. You can still record payment once work is verified.</div>` : ''}
        <div class="input-group">
          <label for="payAmount">Amount (₹) *</label>
          <input type="number" id="payAmount" min="1" step="0.01" value="${escapeHtml(defaultAmt)}" placeholder="e.g., 900">
        </div>
        <div class="input-group">
          <label for="payDate">Payment Date *</label>
          <input type="date" id="payDate" value="${todayIsoDate()}">
        </div>
        <div class="input-group">
          <label for="payMethod">Payment Method</label>
          <select id="payMethod">
            <option value="upi">UPI</option>
            <option value="cash">Cash</option>
            <option value="bank_transfer">Bank Transfer</option>
          </select>
        </div>
        <div class="input-group">
          <label for="payRef">Reference / Note (Optional)</label>
          <input type="text" id="payRef" placeholder="e.g., UPI Ref 612345678901 or paid at site">
        </div>
        <button type="button" class="btn-primary full" onclick="submitMarkPaid(${appId})"><i class="fas fa-check-circle"></i> Confirm &amp; Mark Paid</button>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);
}

async function submitMarkPaid(appId) {
  const user = getCurrentUser(); if (!user) return;
  const amount = parseFloat(document.getElementById('payAmount')?.value);
  const paymentDate = (document.getElementById('payDate')?.value || '').trim();
  const paymentMethod = document.getElementById('payMethod')?.value || 'upi';
  const referenceNote = (document.getElementById('payRef')?.value || '').trim();
  if (!amount || amount <= 0) return toast('Enter a valid positive amount', 'error');
  if (!paymentDate) return toast('Select a payment date', 'error');
  try {
    const res = await apiRequest('POST', '/payments/mark-paid', {
      appId,
      managerEmail: user.email,
      amount,
      paymentDate,
      paymentMethod,
      referenceNote
    });
    document.getElementById('markPaidModal')?.remove();
    toast(res.message || 'Payment marked paid!', 'success');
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
  const user = getCurrentUser();
  const apps = (STATE.applications || []).filter(a => a.status === 'accepted');
  const c = document.getElementById('acceptedList'); if (!c) return;
  if (apps.length === 0) {
    c.innerHTML = `<div class="empty-state"><i class="fas fa-user-check"></i><p>No confirmed workers yet. Confirm a worker request to unlock masked calling, in-app chat, OTP/QR attendance, and payment tracking.</p></div>`;
    return;
  }
  c.innerHTML = apps.map(a => {
    const ts = a.workerTrustScore ?? a.workerProfile?.trustScore ?? 0;
    const tb = getTrustBadge(ts);
    const att = a.attendance;
    const pay = a.payment;
    const safeEmail = (a.workerEmail || '').replace(/'/g, "\\'");
    const qrSrc = att && att.qrSvgUrl
      ? `${API_BASE.replace(/\/api$/, '')}${att.qrSvgUrl}&v=${encodeURIComponent(att.qrToken || att.updatedAt || '')}`
      : '';
    const distTxt = typeof a.distanceKm === 'number' ? `<span><i class="fas fa-location-arrow"></i> ${a.distanceKm.toFixed(1)} km</span>` : '';
    const startTxt = a.startTime ? `<span><i class="fas fa-clock"></i> ${escapeHtml(formatStartTime(a.startTime))}</span>` : '';

    const attPanel = !att
      ? `<p style="font-size:12px;color:var(--text-muted);">Loading site OTP/QR...</p>`
      : (att.status === 'checked_in' || att.status === 'checked_out')
        ? `<div class="payment-receipt">
             <div style="font-weight:800;"><i class="fas fa-check-circle"></i> ${att.status === 'checked_out' ? 'CHECKED OUT' : 'CHECKED IN AT SITE'}</div>
             <div>Method: <b>${escapeHtml((att.method || 'otp').toUpperCase())}</b></div>
             <div>Check-in: ${escapeHtml(formatTimestamp(att.checkInAt))}</div>
             ${typeof att.checkInDistanceKm === 'number' ? `<div>GPS offset: ${att.checkInDistanceKm.toFixed(2)} km</div>` : ''}
             ${att.checkOutAt ? `<div>Check-out: ${escapeHtml(formatTimestamp(att.checkOutAt))}</div>` : ''}
           </div>
           ${att.status === 'checked_in' ? `<button type="button" class="btn-sm ghost" onclick="checkoutAttendance(${a.id})"><i class="fas fa-right-from-bracket"></i> Mark Checked Out</button>` : ''}`
        : `<div class="otp-display" title="Share this 6-digit OTP with the worker at the site">${escapeHtml(att.otpCode || '------')}</div>
           ${qrSrc ? `<div class="qr-preview"><img src="${escapeHtml(qrSrc)}" alt="Site Attendance QR Code"><div class="qr-token-text">${escapeHtml(att.qrToken || '')}</div></div>` : ''}
           <div style="display:flex;justify-content:space-between;align-items:center;font-size:11px;color:var(--text-muted);">
             <span>Expires: ${escapeHtml(formatTimestamp(att.otpExpiresAt))}</span>
             <span>Attempts: ${att.otpAttempts || 0}/${att.maxAttempts || 5}</span>
           </div>
           <button type="button" class="btn-sm ghost" onclick="regenerateAttendance(${a.id})"><i class="fas fa-rotate"></i> Regenerate OTP / QR</button>`;

    const payPanel = pay && pay.status === 'paid'
      ? `<div class="payment-receipt">
           <div style="font-weight:800;"><i class="fas fa-circle-check"></i> PAID · Receipt #PAY-${pay.id}</div>
           <div class="amt">${formatMoney(pay.amount)}</div>
           <div>Date: <b>${escapeHtml(pay.paymentDate)}</b> · ${escapeHtml(formatMethodLabel(pay.paymentMethod))}</div>
           ${pay.referenceNote ? `<div>Ref: ${escapeHtml(pay.referenceNote)}</div>` : ''}
         </div>`
      : `<div class="relay-box">
           <div>Agreed Wage: <b>${escapeHtml(a.wageDisplay || (pay ? formatMoney(pay.amount) + '/' + pay.wageUnit : 'Enter on payment'))}</b></div>
           <small style="color:var(--text-muted);display:block;margin-top:4px;">Record payment with amount, date, and method after work is done.</small>
         </div>
         <button type="button" class="btn-sm success" onclick="openMarkPaidModal(${a.id})"><i class="fas fa-indian-rupee-sign"></i> Mark Paid</button>`;

    return `
    <div class="booking-card">
      <div class="booking-header">
        <div>
          <h4><button type="button" class="client-link" onclick="viewWorker('${safeEmail}', ${a.id})">${escapeHtml(a.workerName)}</button> <span class="trust-mini ${tb.color}">${ts}</span></h4>
          <div class="booking-sub">
            <span><i class="fas fa-briefcase"></i> ${escapeHtml(a.jobTitle)}</span>
            ${distTxt} ${startTxt}
            <span><i class="fas fa-lock"></i> Phone: ${escapeHtml(a.workerMobile || '••••')}</span>
          </div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          ${a.wageDisplay ? `<span class="wage-pill">${escapeHtml(a.wageDisplay)}</span>` : ''}
          <span class="status-badge accepted">Confirmed</span>
        </div>
      </div>
      <div class="booking-grid">
        <div class="booking-panel">
          <h5><span><i class="fas fa-shield-alt"></i> Contact (Masked)</span><span class="status-badge accepted">Unlocked</span></h5>
          <div class="relay-box">
            <div style="font-size:11px;color:var(--text-muted);">Virtual Relay Bridge</div>
            <div class="relay-num">${escapeHtml(a.maskedNumber || 'Active')}</div>
            <div style="font-size:12px;color:var(--text-muted);">Extension: <b>${escapeHtml(a.callSessionCode || '----')}</b> · Personal numbers hidden</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn-sm primary" style="flex:1;" onclick="initiateMaskedCall(${a.id})"><i class="fas fa-phone-volume"></i> Masked Call</button>
            <button type="button" class="btn-sm ghost" style="flex:1;" onclick="openChatByApp(${a.id})"><i class="fas fa-comment"></i> In-App Chat</button>
          </div>
          <button type="button" class="btn-sm ghost" onclick="sendOffer(${a.id})"><i class="fas fa-gift"></i> Send Formal Offer</button>
          ${a.callLogs?.length ? `<small style="color:var(--text-muted);font-size:11px;"><i class="fas fa-history"></i> ${a.callLogs.length} masked call${a.callLogs.length !== 1 ? 's' : ''} logged</small>` : ''}
        </div>
        <div class="booking-panel">
          <h5><span><i class="fas fa-qrcode"></i> Site Attendance OTP/QR</span><span class="status-badge ${escapeHtml((att && att.status) || 'pending')}">${escapeHtml(((att && att.status) || 'pending').replace('_', ' '))}</span></h5>
          ${attPanel}
        </div>
        <div class="booking-panel">
          <h5><span><i class="fas fa-indian-rupee-sign"></i> Payment Record</span><span class="status-badge ${escapeHtml((pay && pay.status) || 'pending')}">${escapeHtml((pay && pay.status) || 'pending')}</span></h5>
          ${payPanel}
        </div>
      </div>
    </div>`;
  }).join('');
}

function closeClientDetails() {
  document.getElementById('clientDetailsModal')?.remove();
}

async function viewWorker(email, appId = null) {
  const currentUser = getCurrentUser();
  const apps = STATE.applications || [];
  const app = appId
    ? apps.find(a => a.id === appId)
    : apps.find(a => (a.workerEmail || '').toLowerCase() === (email || '').toLowerCase());
  let w = app?.workerProfile;
  if (!w && email) {
    try {
      const viewerQ = currentUser ? `?viewerEmail=${encodeURIComponent(currentUser.email)}` : '';
      const res = await apiRequest('GET', `/users/${encodeURIComponent(email)}${viewerQ}`);
      w = res.user;
    } catch { /* fallback to app info */ }
  }
  if (!w && !app) return;

  const name = w?.name || app?.workerName || 'Worker';
  const maskedPhone = app?.workerMobile || w?.mobile || 'Hidden for privacy';
  const addressParts = [w?.city, w?.district, w?.state].filter(Boolean);
  const address = addressParts.length ? addressParts.join(', ') : 'Not specified';
  const ts = w?.trustScore ?? app?.workerTrustScore ?? 0;
  const tb = getTrustBadge(ts);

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
          <div class="job-detail-row"><span>Contact Privacy</span><span>${app && app.contactUnlocked ? `<i class="fas fa-shield-alt" style="color:var(--success);"></i> Masked: ${escapeHtml(app.maskedNumber)} (Ext. ${escapeHtml(app.callSessionCode)})` : `<i class="fas fa-lock" style="color:var(--warning);"></i> ${escapeHtml(maskedPhone)} (Confirm to unlock)`}</span></div>
          <div class="job-detail-row"><span>Address</span><span><i class="fas fa-map-marker-alt" style="color:var(--worker-primary);"></i> ${escapeHtml(address)}</span></div>
          ${app ? `<div class="job-detail-row"><span>Requested Job</span><span>${escapeHtml(app.jobTitle)} <span class="status-badge ${app.status}" style="margin-left:6px;">${app.status === 'accepted' ? 'confirmed' : app.status}</span></span></div>` : ''}
          ${app && typeof app.distanceKm === 'number' ? `<div class="job-detail-row"><span>Distance</span><span>${app.distanceKm.toFixed(1)} km from site</span></div>` : ''}
          <div class="job-detail-row"><span>Work Type</span><span>${escapeHtml(w?.workType || '-')}</span></div>
          <div class="job-detail-row"><span>Experience</span><span>${escapeHtml(w?.experience || '-')}</span></div>
          <div class="job-detail-row"><span>Work Timings</span><span>${escapeHtml(w?.timing || '-')}</span></div>
          <div class="job-detail-row"><span>Skill Tests Passed</span><span>${escapeHtml((w?.skillTestPassed || []).join(', ') || 'None')}</span></div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          ${app && app.contactUnlocked ? `
            <button type="button" class="btn-primary full" style="flex:1;" onclick="closeClientDetails(); initiateMaskedCall(${app.id})"><i class="fas fa-phone-volume"></i> Masked Call</button>
            <button type="button" class="btn-outline full" style="flex:1;" onclick="closeClientDetails(); openChatByApp(${app.id})"><i class="fas fa-comment"></i> In-App Chat</button>
          ` : ''}
          ${app && app.status === 'pending' ? `
            <button type="button" class="btn-sm success" style="padding:12px 18px;flex:1;" onclick="respondApplication(${app.id},'confirmed'); closeClientDetails();"><i class="fas fa-check"></i> Confirm &amp; Unlock</button>
            <button type="button" class="btn-sm danger" style="padding:12px 18px;" onclick="respondApplication(${app.id},'rejected'); closeClientDetails();"><i class="fas fa-times"></i> Decline</button>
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
      return `<div class="notif-item" style="cursor:pointer;" onclick="viewWorker('${safeEmail}', ${n.appId})"><div class="notif-text">${escapeHtml(n.text)}</div><div class="notif-actions"><button class="btn-sm success" onclick="respondApplication(${n.appId},'confirmed');event.stopPropagation()">Confirm</button><button class="btn-sm danger" onclick="respondApplication(${n.appId},'rejected');event.stopPropagation()">Decline</button></div></div>`;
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
  const latEl = document.getElementById('acc_lat');
  const lngEl = document.getElementById('acc_lng');
  const stEl = document.getElementById('accGeoStatus');
  if (latEl) latEl.value = user.latitude ?? '';
  if (lngEl) lngEl.value = user.longitude ?? '';
  if (stEl) {
    stEl.textContent = user.locationSource === 'exact'
      ? `Saved exact GPS pin: ${Number(user.latitude).toFixed(4)}, ${Number(user.longitude).toFixed(4)}`
      : user.locationSource === 'city_center'
        ? `Using ${user.city || user.district} city center coordinates.`
        : 'No coordinates saved yet.';
  }
}

async function saveManagerProfile() {
  const user = getCurrentUser(); if (!user) return;
  const payload = {};
  ['name','mobile','workType','experience','state','district','city','education'].forEach(f => {
    const el = document.getElementById('acc_' + f);
    if (el) payload[f] = el.value;
  });
  const latVal = (document.getElementById('acc_lat')?.value || '').trim();
  const lngVal = (document.getElementById('acc_lng')?.value || '').trim();
  if (latVal !== '' || lngVal !== '') {
    payload.latitude = latVal;
    payload.longitude = lngVal;
  }
  try {
    const res = await apiRequest('PUT', `/users/${encodeURIComponent(user.email)}`, payload);
    setCurrentUser(res.user);
    document.getElementById('managerName').textContent = res.user.name.split(' ')[0];
    document.getElementById('managerAvatar').textContent = res.user.name.charAt(0).toUpperCase();
    toast(res.message || 'Profile updated!', 'success');
    loadManagerProfile();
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
  if (name === 'post-job') {
    const stEl = document.getElementById('jobStartTime');
    if (stEl && !stEl.value) stEl.value = defaultNextHourLocal();
  }
  if (name === 'payments') {
    if (user.profession === 'worker') renderPaymentsSection('workerPaymentsList', 'workerPaymentSummary', false);
    else renderPaymentsSection('managerPaymentsList', 'managerPaymentSummary', true);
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
  if (document.body.classList.contains('admin-theme')) initAdminDashboard();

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

// ============================================
// PHASE-2/3: RANKING, BENCHMARK, MIN WAGE,
// TELUGU VOICE, 60s VOICE NOTES, OTP, RATINGS,
// MISUSE REPORTS & ADMIN DASHBOARD
// ============================================
let pendingVoiceNote = { data: '', mime: '', durationSec: 0 };
let voiceMediaRecorder = null;
let voiceRecChunks = [];
let voiceRecInterval = null;
let voiceRecSeconds = 0;

async function runLiveMinWageCheck() {
  const role = (document.getElementById('jobRole')?.value || 'General').trim();
  const amount = parseFloat(document.getElementById('jobWageAmount')?.value);
  const unit = document.getElementById('jobWageUnit')?.value || 'day';
  const banner = document.getElementById('minWageWarning');
  if (!banner) return;
  if (!amount || amount <= 0) { banner.style.display = 'none'; return; }
  const user = (() => { try { return JSON.parse(localStorage.getItem('wc_currentUser') || '{}'); } catch { return {}; } })();
  try {
    const res = await apiRequest('GET', `/wage-check?role=${encodeURIComponent(role)}&amount=${encodeURIComponent(amount)}&wageUnit=${encodeURIComponent(unit)}&city=${encodeURIComponent(user.city || '')}`);
    banner.style.display = 'block';
    banner.className = 'wage-warning-banner' + (res.belowMinWage ? '' : ' ok');
    banner.innerHTML = `<i class="fas ${res.belowMinWage ? 'fa-triangle-exclamation' : 'fa-circle-check'}"></i> ${escapeHtml(res.message)}`;
  } catch { /* ignore */ }
}

async function openRankedWorkersModal(jobId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('GET', `/jobs/${jobId}/ranked-workers?email=${encodeURIComponent(user.email)}`);
    const workers = res.rankedWorkers || [];
    document.getElementById('rankedWorkersModal')?.remove();
    const listHtml = workers.length === 0
      ? `<div class="empty-state"><i class="fas fa-users"></i><p>No workers registered yet.</p></div>`
      : workers.map(w => `
        <div class="booking-card" style="padding:14px;margin-bottom:10px;">
          <div style="display:flex;align-items:center;gap:12px;justify-content:space-between;flex-wrap:wrap;">
            <div style="display:flex;align-items:center;gap:10px;">
              <span class="rank-badge">#${w.rank}</span>
              <div>
                <h4 style="margin:0;font-size:15px;">${escapeHtml(w.name)} ${w.otpVerified ? '<i class="fas fa-check-circle" style="color:var(--success);font-size:13px;" title="OTP Verified"></i>' : ''}</h4>
                <small style="color:var(--text-muted);">${escapeHtml((w.jobRoles || []).join(', ') || 'Worker')} · Phone: ${escapeHtml(w.mobile || '••••')}</small>
              </div>
            </div>
            <div style="text-align:right;">
              <div style="font-size:20px;font-weight:900;color:var(--worker-primary);">${w.rankScore}<span style="font-size:12px;color:var(--text-muted);">/100</span></div>
              <small style="color:var(--text-muted);">Skill ${w.breakdown.skill}% · Dist ${w.breakdown.distance}% · Rate ${w.breakdown.rating}% · Rel ${w.breakdown.reliability}%</small>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;">
            ${(w.topReasons || []).map(r => `<span class="reason-chip"><i class="fas fa-check"></i> ${escapeHtml(r.label)}</span>`).join('')}
          </div>
        </div>`).join('');
    document.body.insertAdjacentHTML('beforeend', `
      <div id="rankedWorkersModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='rankedWorkersModal') this.remove()">
        <div class="auth-card glass" style="max-width:680px;">
          <button type="button" class="close-btn" onclick="document.getElementById('rankedWorkersModal').remove()"><i class="fas fa-times"></i></button>
          <h2 style="font-size:20px;margin-bottom:4px;"><i class="fas fa-ranking-star"></i> Ranked Workers — ${escapeHtml(res.job?.role || '')}</h2>
          <p class="sub" style="margin-bottom:14px;">Weighted by Skill (40%), Distance (25%), Rating (20%), Reliability (15%). Top 3 reasons shown per worker.</p>
          ${listHtml}
        </div>
      </div>`);
  } catch (err) {
    toast(err.message, 'error');
  }
}

function renderBenchmarkHtml(data) {
  const passClass = data.passesTarget ? 'ok' : '';
  return `
    <div class="wage-warning-banner ${passClass}" style="margin-bottom:16px;">
      <i class="fas ${data.passesTarget ? 'fa-circle-check' : 'fa-triangle-exclamation'}"></i>
      30-Case Benchmark: Best worker in <b>Top 3 in ${data.top3Hits}/${data.totalCases} (${data.top3RatePct}%)</b> — Target ≥ ${data.targetPct}% · Top-1: ${data.top1RatePct}% · MRR: ${data.meanReciprocalRank}
    </div>
    <div class="table-scroll">
    <table class="data-table"><thead><tr><th>Case</th><th>Role</th><th>City</th><th>Predicted Rank</th><th>Top-3 Hit</th><th>Top Reasons</th></tr></thead><tbody>
      ${(data.cases || []).slice(0, 30).map(c => `
        <tr>
          <td>#${c.caseId}</td>
          <td>${escapeHtml(c.role)}</td>
          <td>${escapeHtml(c.city)}</td>
          <td><b>#${c.predictedRank}</b></td>
          <td><span class="status-badge ${c.top3Hit ? 'accepted' : 'rejected'}">${c.top3Hit ? 'PASS' : 'MISS'}</span></td>
          <td style="font-size:11px;color:var(--text-muted);">${escapeHtml((c.topReasons || []).join(' · '))}</td>
        </tr>`).join('')}
    </tbody></table></div>`;
}

// ============================================
// WORKER DETAILS & RANKING PAGE
// ============================================
let _wdCurrentJobId = null;

function populateWorkerDetailsSelect() {
  // Kept for compatibility; selects latest job automatically if none chosen
  if (!_wdCurrentJobId && (STATE.jobs || []).length > 0) {
    _wdCurrentJobId = STATE.jobs[0].id;
  }
}

async function callRankedWorker(workerEmail, appId) {
  if (appId) {
    return initiateMaskedCall(appId);
  }
  const match = (STATE.applications || []).find(
    a => (a.workerEmail || '').toLowerCase() === String(workerEmail || '').toLowerCase() && a.status === 'accepted'
  );
  if (match) return initiateMaskedCall(match.id);
  toast('Confirm this worker on a job to unlock masked calling, or send an Offer first.', 'info');
}

async function offerRankedWorker(workerEmail, workerName, jobId, appId) {
  const user = getCurrentUser(); if (!user) return;
  if (appId) {
    return sendOffer(appId);
  }
  const existingApp = (STATE.applications || []).find(
    a => (a.workerEmail || '').toLowerCase() === String(workerEmail || '').toLowerCase()
      && (!jobId || String(a.jobId) === String(jobId))
  );
  if (existingApp) {
    return sendOffer(existingApp.id);
  }
  const job = (STATE.jobs || []).find(j => String(j.id) === String(jobId)) || (STATE.jobs || [])[0];
  const text = job
    ? `Job Offer from ${user.name}: ${job.role || job.title} at ${job.location || job.city || 'our site'} (${job.wageDisplay || 'Competitive wage'}). Reply here to accept!`
    : `Job Offer from ${user.name}: We would like to hire you. Please reply here to confirm availability.`;
  try {
    await apiRequest('POST', '/messages', {
      senderEmail: user.email,
      receiverEmail: workerEmail,
      text
    });
    toast(`Offer sent to ${workerName || 'worker'}!`, 'success');
    await syncManagerDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function loadWorkerDetailsForJob(jobId) {
  const user = getCurrentUser(); if (!user) return;
  const listEl = document.getElementById('wdRankedWorkersList');
  const top3El = document.getElementById('wdTopThreeWorkers');
  if (!listEl) return;
  const activeJobId = jobId || _wdCurrentJobId || (STATE.jobs || [])[0]?.id || '';
  if (!activeJobId) {
    if (top3El) top3El.innerHTML = `<div class="empty-state"><i class="fas fa-trophy"></i><p>Post a job to see the top 3 workers.</p></div>`;
    listEl.innerHTML = `<div class="empty-state"><i class="fas fa-users"></i><p>No active job posts yet. Workers will appear here once a job is available.</p></div>`;
    return;
  }
  _wdCurrentJobId = activeJobId;
  listEl.innerHTML = `<div class="empty-state"><i class="fas fa-spinner fa-spin"></i><p>Loading worker details &amp; ranking...</p></div>`;
  if (top3El) top3El.innerHTML = `<div class="empty-state"><i class="fas fa-spinner fa-spin"></i><p>Loading top 3 workers...</p></div>`;
  try {
    const res = await apiRequest('GET', `/jobs/${activeJobId}/ranked-workers?email=${encodeURIComponent(user.email)}`);
    const workers = res.rankedWorkers || [];
    if (workers.length === 0) {
      if (top3El) top3El.innerHTML = `<div class="empty-state"><i class="fas fa-trophy"></i><p>No workers registered yet.</p></div>`;
      listEl.innerHTML = `<div class="empty-state"><i class="fas fa-users"></i><p>No workers registered yet.</p></div>`;
      return;
    }
    if (top3El) {
      const top3 = workers.slice(0, 3);
      top3El.innerHTML = top3.map((w, idx) => {
        const safeEmail = (w.email || '').replace(/'/g, "\\'");
        const safeName = (w.name || 'Worker').replace(/'/g, "\\'");
        const appMatch = (STATE.applications || []).find(
          a => (a.workerEmail || '').toLowerCase() === String(w.email || '').toLowerCase()
            && String(a.jobId) === String(activeJobId)
        );
        const appIdArg = appMatch ? appMatch.id : 'null';
        const distTxt = typeof w.distanceKm === 'number' ? `${w.distanceKm.toFixed(1)} km` : 'N/A';
        const medal = idx === 0 ? 'gold' : idx === 1 ? 'silver' : 'bronze';
        return `
          <div class="wd-top3-card ${medal}">
            <div class="wd-top3-head">
              <span class="wd-medal ${medal}">#${w.rank}</span>
              <span class="wd-top3-score">${w.rankScore}<small>/100</small></span>
            </div>
            <h4 class="wd-top3-name">${escapeHtml(w.name)} ${w.otpVerified ? '<i class="fas fa-check-circle" style="color:var(--success);font-size:12px;"></i>' : ''}</h4>
            <p class="wd-top3-meta">${escapeHtml((w.jobRoles || []).join(', ') || 'Worker')} · ${escapeHtml(distTxt)}</p>
            <div class="wd-top3-reasons">
              ${(w.topReasons || []).map(r => `<span class="reason-chip"><i class="fas fa-check"></i> ${escapeHtml(r.label)}</span>`).join('')}
            </div>
            <div class="wd-top3-actions">
              <button type="button" class="btn-sm primary" onclick="callRankedWorker('${safeEmail}', ${appIdArg})"><i class="fas fa-phone-volume"></i> Call</button>
              <button type="button" class="btn-sm success" onclick="offerRankedWorker('${safeEmail}', '${safeName}', ${activeJobId}, ${appIdArg})"><i class="fas fa-gift"></i> Offer</button>
            </div>
          </div>`;
      }).join('');
    }
    listEl.innerHTML = workers.map(w => {
      const safeEmail = (w.email || '').replace(/'/g, "\\'");
      const safeName = (w.name || 'Worker').replace(/'/g, "\\'");
      const b = w.breakdown || { skill: 0, distance: 0, rating: 0, reliability: 0 };
      const distTxt = typeof w.distanceKm === 'number' ? `${w.distanceKm.toFixed(1)} km` : 'Not shared';
      const shows = w.showsCount ?? 0;
      const noShows = w.noShowsCount ?? 0;
      const ratingTxt = w.ratingCount ? `${Number(w.avgRating || 0).toFixed(1)}/5 (${w.ratingCount})` : 'New (3.8 prior)';
      const appMatch = (STATE.applications || []).find(
        a => (a.workerEmail || '').toLowerCase() === String(w.email || '').toLowerCase()
          && String(a.jobId) === String(activeJobId)
      );
      const appIdArg = appMatch ? appMatch.id : 'null';
      return `
        <div class="booking-card wd-worker-card">
          <div class="booking-header">
            <div style="display:flex;align-items:center;gap:12px;min-width:0;">
              <span class="rank-badge">#${w.rank}</span>
              <div style="min-width:0;">
                <h4 style="margin:0;font-size:16px;">
                  ${escapeHtml(w.name)}
                  ${w.otpVerified ? '<i class="fas fa-check-circle" style="color:var(--success);font-size:13px;" title="OTP Verified"></i>' : ''}
                </h4>
                <div class="booking-sub">
                  <span><i class="fas fa-tools"></i> ${escapeHtml((w.jobRoles || []).join(', ') || 'Worker')}</span>
                  <span><i class="fas fa-map-marker-alt"></i> ${escapeHtml([w.village, w.city, w.district].filter(Boolean).join(', ') || 'Location N/A')}</span>
                  <span><i class="fas fa-lock"></i> ${escapeHtml(w.mobile || '••••')}</span>
                </div>
              </div>
            </div>
            <div style="text-align:right;">
              <div style="font-size:24px;font-weight:900;color:#c2410c;">${w.rankScore}<span style="font-size:12px;color:var(--text-muted);">/100</span></div>
              <small style="color:var(--text-muted);">Overall Rank Score</small>
            </div>
          </div>

          <div class="wd-stats-pills">
            <span class="job-tag"><i class="fas fa-route"></i> Distance: <b>${escapeHtml(distTxt)}</b></span>
            <span class="job-tag"><i class="fas fa-star" style="color:#d97706;"></i> Rating: <b>${escapeHtml(ratingTxt)}</b></span>
            <span class="job-tag"><i class="fas fa-calendar-check" style="color:#047857;"></i> Shows: <b>${shows}</b> / No-shows: <b>${noShows}</b></span>
            <span class="job-tag"><i class="fas fa-briefcase"></i> Exp: <b>${escapeHtml(w.experience || 'Fresher')}</b></span>
          </div>

          <div class="wd-breakdown-grid">
            <div class="wd-bar-row"><span>Skill (40%)</span><div class="wd-bar-track"><div class="wd-bar-fill" style="width:${b.skill}%"></div></div><b>${b.skill}%</b></div>
            <div class="wd-bar-row"><span>Distance (25%)</span><div class="wd-bar-track"><div class="wd-bar-fill dist" style="width:${b.distance}%"></div></div><b>${b.distance}%</b></div>
            <div class="wd-bar-row"><span>Rating (20%)</span><div class="wd-bar-track"><div class="wd-bar-fill rate" style="width:${b.rating}%"></div></div><b>${b.rating}%</b></div>
            <div class="wd-bar-row"><span>Reliability (15%)</span><div class="wd-bar-track"><div class="wd-bar-fill rel" style="width:${b.reliability}%"></div></div><b>${b.reliability}%</b></div>
          </div>

          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;align-items:center;justify-content:space-between;">
            <div style="display:flex;flex-wrap:wrap;gap:6px;">
              ${(w.topReasons || []).map(r => `<span class="reason-chip"><i class="fas fa-check"></i> ${escapeHtml(r.label)}</span>`).join('')}
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:8px;">
              <button type="button" class="btn-sm primary" onclick="callRankedWorker('${safeEmail}', ${appIdArg})"><i class="fas fa-phone-volume"></i> Call</button>
              <button type="button" class="btn-sm success" onclick="offerRankedWorker('${safeEmail}', '${safeName}', ${activeJobId}, ${appIdArg})"><i class="fas fa-gift"></i> Offer</button>
              <button type="button" class="btn-sm ghost" onclick="viewWorker('${safeEmail}', ${appIdArg})"><i class="fas fa-user"></i> View Profile</button>
            </div>
          </div>
        </div>`;
    }).join('');
  } catch (err) {
    listEl.innerHTML = `<div class="wage-warning-banner">${escapeHtml(err.message)}</div>`;
  }
}

async function loadWorkerDetailsPage(preferredJobId = null) {
  if (preferredJobId) _wdCurrentJobId = preferredJobId;
  populateWorkerDetailsSelect();
  const selectedId = _wdCurrentJobId || (STATE.jobs || [])[0]?.id || '';
  await Promise.all([
    loadWorkerDetailsForJob(selectedId),
    (async () => {
      const bv = document.getElementById('wdBenchmarkView');
      if (!bv) return;
      try {
        const data = await apiRequest('GET', '/ranking/benchmark');
        bv.innerHTML = renderBenchmarkHtml(data);
      } catch (err) {
        bv.innerHTML = `<div class="wage-warning-banner">${escapeHtml(err.message)}</div>`;
      }
    })()
  ]);
}

async function openRankingBenchmarkModal() {
  try {
    const data = await apiRequest('GET', '/ranking/benchmark');
    document.getElementById('benchmarkModal')?.remove();
    document.body.insertAdjacentHTML('beforeend', `
      <div id="benchmarkModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='benchmarkModal') this.remove()">
        <div class="auth-card glass" style="max-width:780px;">
          <button type="button" class="close-btn" onclick="document.getElementById('benchmarkModal').remove()"><i class="fas fa-times"></i></button>
          <h2 style="font-size:20px;margin-bottom:10px;"><i class="fas fa-chart-line"></i> 30-Case Ranking Evaluation</h2>
          ${renderBenchmarkHtml(data)}
        </div>
      </div>`);
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function lookupPincodeInto(pinId, villId, stateId, distId, statusId) {
  const pin = (document.getElementById(pinId)?.value || '').trim();
  const vill = (document.getElementById(villId)?.value || '').trim();
  const stEl = document.getElementById(statusId);
  if (!pin && !vill) return toast('Enter a 6-digit pincode or village name', 'error');
  try {
    const res = await apiRequest('GET', `/geo/lookup?pincode=${encodeURIComponent(pin)}&village=${encodeURIComponent(vill)}`);
    const loc = res.location;
    if (document.getElementById(villId)) document.getElementById(villId).value = loc.village || '';
    if (document.getElementById(pinId)) document.getElementById(pinId).value = loc.pincode || '';
    if (document.getElementById(stateId)) document.getElementById(stateId).value = loc.state || '';
    if (stateId.startsWith('w_')) { updateDistricts('w'); }
    if (document.getElementById(distId)) document.getElementById(distId).value = loc.district || '';
    if (document.getElementById('acc_city')) document.getElementById('acc_city').value = loc.city || '';
    if (document.getElementById('acc_lat')) document.getElementById('acc_lat').value = Number(loc.latitude).toFixed(6);
    if (document.getElementById('acc_lng')) document.getElementById('acc_lng').value = Number(loc.longitude).toFixed(6);
    if (stEl) stEl.textContent = `Resolved ${loc.village}, ${loc.city} (${loc.pincode}) → ${loc.latitude}, ${loc.longitude}`;
    toast(`Location found: ${loc.village}, ${loc.city}`, 'success');
  } catch (err) {
    if (stEl) stEl.textContent = err.message;
    toast(err.message, 'error');
  }
}

function _getSpeechRecognition() {
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

function startTeluguVoiceRegister() {
  const SR = _getSpeechRecognition();
  const stEl = document.getElementById('voiceRegStatus');
  if (!SR) {
    if (stEl) stEl.textContent = 'Voice input requires Chrome/Edge. Speak Telugu role/city or type manually.';
    return toast('Speech recognition not supported in this browser', 'error');
  }
  const rec = new SR();
  rec.lang = 'te-IN';
  rec.interimResults = false;
  if (stEl) stEl.textContent = 'వినడం జరుగుతోంది... (Listening in Telugu: say skill, city/pincode, phone)';
  rec.onresult = async (ev) => {
    const transcript = ev.results?.[0]?.[0]?.transcript || '';
    try {
      const parsed = await apiRequest('POST', '/voice/parse', { transcript });
      if (parsed.role && document.getElementById('w_jobRole')) document.getElementById('w_jobRole').value = parsed.role;
      if (parsed.phone && document.getElementById('w_mobile')) document.getElementById('w_mobile').value = parsed.phone;
      if (parsed.pincode && document.getElementById('w_pincode')) document.getElementById('w_pincode').value = parsed.pincode;
      if (parsed.locationInfo) {
        if (document.getElementById('w_village')) document.getElementById('w_village').value = parsed.locationInfo.village || '';
        if (document.getElementById('w_state')) { document.getElementById('w_state').value = parsed.locationInfo.state || ''; updateDistricts('w'); }
        if (document.getElementById('w_district')) document.getElementById('w_district').value = parsed.locationInfo.district || '';
      }
      if (stEl) stEl.textContent = `Heard: "${transcript}" → Role: ${parsed.role || '-'}, City: ${parsed.city || '-'}`;
      toast(parsed.teluguSummary || 'Voice details filled!', 'success');
    } catch (err) {
      if (stEl) stEl.textContent = err.message;
    }
  };
  rec.onerror = (e) => { if (stEl) stEl.textContent = `Voice error: ${e.error}`; };
  rec.start();
}

function startTeluguVoiceSearch() {
  const SR = _getSpeechRecognition();
  const stEl = document.getElementById('voiceSearchStatus');
  if (!SR) {
    if (stEl) stEl.textContent = 'Voice search requires Chrome/Edge. Type Telugu or English keywords above.';
    return toast('Speech recognition not supported in this browser', 'error');
  }
  const rec = new SR();
  rec.lang = 'te-IN';
  rec.interimResults = false;
  if (stEl) stEl.textContent = 'వినడం జరుగుతోంది... (Say e.g. "గుంటూరు ఎలక్ట్రీషియన్")';
  rec.onresult = async (ev) => {
    const transcript = ev.results?.[0]?.[0]?.transcript || '';
    try {
      const parsed = await apiRequest('POST', '/voice/parse', { transcript });
      const inp = document.getElementById('jobSearch');
      if (inp) inp.value = parsed.searchQuery || transcript;
      renderWorkerJobs(parsed.searchQuery || transcript);
      if (stEl) stEl.textContent = `Heard: "${transcript}" → Searching "${parsed.searchQuery}"`;
      if ('speechSynthesis' in window && parsed.teluguSummary) {
        const u = new SpeechSynthesisUtterance(parsed.teluguSummary);
        u.lang = 'te-IN';
        window.speechSynthesis.speak(u);
      }
    } catch (err) {
      if (stEl) stEl.textContent = err.message;
    }
  };
  rec.onerror = (e) => { if (stEl) stEl.textContent = `Voice error: ${e.error}`; };
  rec.start();
}

function speakTeluguAlert(jobId) {
  const job = (STATE.jobs || []).find(j => j.id === jobId);
  if (!job) return;
  const role = job.role || job.title || 'Job';
  const loc = job.location || job.city || '';
  const wage = job.wageDisplay || '';
  let text = job.teluguAlertText || `కొత్త ${role} ఉద్యోగం ${loc} లో ఉంది. వేతనం ${wage}.`;
  if (currentLang === 'hi') {
    text = `नई ${role} नौकरी ${loc} में उपलब्ध है। मजदूरी ${wage}।`;
  } else if (currentLang === 'en') {
    text = `New ${role} job at ${loc}. Wage is ${wage}.`;
  }
  if (speakText(text, currentLang)) {
    const label = currentLang === 'te' ? 'తెలుగులో చదువుతోంది...' : currentLang === 'hi' ? 'हिन्दी में पढ़कर सुना रहे हैं...' : 'Reading job alert aloud...';
    const tEl = document.getElementById('toast');
    if (tEl) {
      tEl.textContent = label;
      tEl.className = 'toast info';
      clearTimeout(toast._timer);
      toast._timer = setTimeout(() => tEl.classList.add('hidden'), 2600);
    }
  } else {
    toast(text, 'info');
  }
}

async function triggerIvrAlert(jobId) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', `/jobs/${jobId}/ivr-alert`, { workerEmail: user.email });
    toast(res.message || 'Simulated IVR alert sent!', 'success');
    if ('speechSynthesis' in window && res.teluguAlertText) {
      const u = new SpeechSynthesisUtterance(res.teluguAlertText);
      u.lang = 'te-IN';
      window.speechSynthesis.speak(u);
    }
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function startJobVoiceNote() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    return toast('Microphone recording not supported in this browser', 'error');
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    voiceRecChunks = [];
    voiceRecSeconds = 0;
    voiceMediaRecorder = new MediaRecorder(stream);
    voiceMediaRecorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) voiceRecChunks.push(e.data); };
    voiceMediaRecorder.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      const mime = voiceMediaRecorder.mimeType || 'audio/webm';
      const blob = new Blob(voiceRecChunks, { type: mime });
      const reader = new FileReader();
      reader.onloadend = () => {
        pendingVoiceNote = { data: reader.result, mime, durationSec: Math.max(1, voiceRecSeconds) };
        const preview = document.getElementById('voiceNotePreview');
        if (preview) { preview.src = pendingVoiceNote.data; preview.style.display = 'block'; }
        const clr = document.getElementById('btnVoiceRecClear');
        if (clr) clr.style.display = 'inline-flex';
        const st = document.getElementById('voiceRecStatus');
        if (st) st.textContent = `Voice note ready (${pendingVoiceNote.durationSec}s). It will be attached when you click Post Job.`;
      };
      reader.readAsDataURL(blob);
    };
    voiceMediaRecorder.start();
    document.getElementById('btnVoiceRecStart').disabled = true;
    document.getElementById('btnVoiceRecStop').disabled = false;
    document.getElementById('voiceRecStatus').textContent = 'Recording... Speak job details clearly.';
    voiceRecInterval = setInterval(() => {
      voiceRecSeconds++;
      setText('voiceRecTimer', `${voiceRecSeconds}s / 60s`);
      if (voiceRecSeconds >= 60) stopJobVoiceNote();
    }, 1000);
  } catch (err) {
    toast(`Microphone error: ${err.message}`, 'error');
  }
}

function stopJobVoiceNote() {
  if (voiceRecInterval) { clearInterval(voiceRecInterval); voiceRecInterval = null; }
  if (voiceMediaRecorder && voiceMediaRecorder.state === 'recording') voiceMediaRecorder.stop();
  const s = document.getElementById('btnVoiceRecStart'); if (s) s.disabled = false;
  const st = document.getElementById('btnVoiceRecStop'); if (st) st.disabled = true;
}

function clearJobVoiceNote() {
  pendingVoiceNote = { data: '', mime: '', durationSec: 0 };
  voiceRecSeconds = 0;
  setText('voiceRecTimer', '0s / 60s');
  const p = document.getElementById('voiceNotePreview'); if (p) { p.src = ''; p.style.display = 'none'; }
  const c = document.getElementById('btnVoiceRecClear'); if (c) c.style.display = 'none';
}

async function openVerifyOtpModal() {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('POST', '/auth/verify-otp/send', { email: user.email });
    document.getElementById('verifyOtpModal')?.remove();
    document.body.insertAdjacentHTML('beforeend', `
      <div id="verifyOtpModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='verifyOtpModal') this.remove()">
        <div class="auth-card glass" style="max-width:440px;">
          <button type="button" class="close-btn" onclick="document.getElementById('verifyOtpModal').remove()"><i class="fas fa-times"></i></button>
          <h2 style="font-size:20px;margin-bottom:6px;"><i class="fas fa-shield-alt"></i> Verify Account by OTP</h2>
          <div class="otp-notice">Demo OTP sent to ${escapeHtml(res.email)}: <strong style="letter-spacing:2px;">${escapeHtml(res.demoOtp)}</strong></div>
          <div class="input-group">
            <label for="verifyOtpCode">Enter 6-digit OTP</label>
            <input type="text" id="verifyOtpCode" maxlength="6" inputmode="numeric" placeholder="123456">
          </div>
          <button type="button" class="btn-primary full" onclick="confirmAccountOtp()">Verify Account</button>
        </div>
      </div>`);
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function confirmAccountOtp() {
  const user = getCurrentUser(); if (!user) return;
  const otp = (document.getElementById('verifyOtpCode')?.value || '').trim();
  try {
    const res = await apiRequest('POST', '/auth/verify-otp/confirm', { email: user.email, otp });
    if (res.user) setCurrentUser(res.user);
    document.getElementById('verifyOtpModal')?.remove();
    toast(res.message || 'Account verified!', 'success');
  } catch (err) {
    toast(err.message, 'error');
  }
}

function openReportModal(reportedEmail, jobId, appId) {
  document.getElementById('reportModal')?.remove();
  document.body.insertAdjacentHTML('beforeend', `
    <div id="reportModal" class="modal-overlay" style="display:flex;" onclick="if(event.target.id==='reportModal') this.remove()">
      <div class="auth-card glass" style="max-width:460px;">
        <button type="button" class="close-btn" onclick="document.getElementById('reportModal').remove()"><i class="fas fa-times"></i></button>
        <h2 style="font-size:20px;margin-bottom:6px;"><i class="fas fa-flag"></i> Report Misuse</h2>
        <div class="input-group">
          <label for="repCategory">Category</label>
          <select id="repCategory">
            <option value="underpayment">Underpayment / Below Min Wage</option>
            <option value="fraud">Fraud / Scam</option>
            <option value="fake_job">Fake Job</option>
            <option value="no_show">No-Show</option>
            <option value="harassment">Harassment</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div class="input-group">
          <label for="repDesc">Details *</label>
          <textarea id="repDesc" rows="3" placeholder="Describe the issue clearly..."></textarea>
        </div>
        <button type="button" class="btn-primary full" onclick="submitMisuseReport('${escapeHtml(reportedEmail).replace(/'/g, "\\'")}', ${jobId || 'null'}, ${appId || 'null'})">Submit Report</button>
      </div>
    </div>`);
}

async function submitMisuseReport(reportedEmail, jobId, appId) {
  const user = getCurrentUser(); if (!user) return;
  const category = document.getElementById('repCategory')?.value || 'other';
  const description = (document.getElementById('repDesc')?.value || '').trim();
  if (!description) return toast('Please describe the issue', 'error');
  try {
    const res = await apiRequest('POST', '/reports', {
      reporterEmail: user.email, reportedEmail, jobId, appId, category, description
    });
    document.getElementById('reportModal')?.remove();
    toast(res.message || 'Report submitted!', 'success');
  } catch (err) {
    toast(err.message, 'error');
  }
}

const ADMIN_STATE = {
  users: [],
  reports: [],
  auditLogs: [],
  stats: {},
  benchmark: null,
  userRoleFilter: 'all',
  reportFilter: 'all',
  auditFilter: 'all'
};

function _toggleChipGroup(selector, activeBtn) {
  document.querySelectorAll(selector).forEach(b => {
    b.classList.remove('primary');
    b.classList.add('ghost');
  });
  if (activeBtn) {
    activeBtn.classList.remove('ghost');
    activeBtn.classList.add('primary');
  }
}

function setAdminUserRoleFilter(role, btn) {
  ADMIN_STATE.userRoleFilter = role;
  _toggleChipGroup('[data-role-filter]', btn);
  renderAdminUsers();
}

function setAdminReportFilter(status, btn) {
  ADMIN_STATE.reportFilter = status;
  _toggleChipGroup('[data-rep-filter]', btn);
  renderAdminReports();
}

function setAdminAuditFilter(status, btn) {
  ADMIN_STATE.auditFilter = status;
  _toggleChipGroup('[data-aud-filter]', btn);
  renderAdminAudit();
}

function renderAdminHealthBars() {
  const el = document.getElementById('adminHealthBars');
  if (!el) return;
  const users = ADMIN_STATE.users || [];
  const totalUsers = users.length || 1;
  const verifiedCount = users.filter(u => u.otpVerified).length;
  const verifiedPct = Math.round((verifiedCount / totalUsers) * 100);
  const workerPct = Math.round(((ADMIN_STATE.stats.workers ?? 0) / totalUsers) * 100);
  const empPct = Math.round(((ADMIN_STATE.stats.employers ?? 0) / totalUsers) * 100);
  const reports = ADMIN_STATE.reports || [];
  const resolvedCount = reports.filter(r => r.status === 'resolved').length;
  const resolvedPct = reports.length ? Math.round((resolvedCount / reports.length) * 100) : 100;
  const benchPct = ADMIN_STATE.benchmark?.top3RatePct ?? 0;

  el.innerHTML = `
    <div class="wd-bar-row admin-bar"><span>OTP Verified</span><div class="wd-bar-track"><div class="wd-bar-fill rel" style="width:${verifiedPct}%"></div></div><b>${verifiedPct}%</b></div>
    <div class="wd-bar-row admin-bar"><span>Workers Share</span><div class="wd-bar-track"><div class="wd-bar-fill" style="width:${workerPct}%"></div></div><b>${workerPct}%</b></div>
    <div class="wd-bar-row admin-bar"><span>Employers Share</span><div class="wd-bar-track"><div class="wd-bar-fill dist" style="width:${empPct}%"></div></div><b>${empPct}%</b></div>
    <div class="wd-bar-row admin-bar"><span>Reports Resolved</span><div class="wd-bar-track"><div class="wd-bar-fill rel" style="width:${resolvedPct}%"></div></div><b>${resolvedPct}%</b></div>
    <div class="wd-bar-row admin-bar"><span>Ranking Top-3</span><div class="wd-bar-track"><div class="wd-bar-fill rate" style="width:${Math.min(100, benchPct)}%"></div></div><b>${benchPct}%</b></div>
  `;
}

function renderAdminUsers() {
  const ul = document.getElementById('adminUsersList');
  if (!ul) return;
  const q = (document.getElementById('adminUserSearch')?.value || '').trim().toLowerCase();
  const rf = ADMIN_STATE.userRoleFilter;
  const filtered = (ADMIN_STATE.users || []).filter(u => {
    const role = String(u.role || '').toLowerCase();
    if (rf === 'employer' && role !== 'employer' && role !== 'manager') return false;
    else if (rf !== 'all' && rf !== 'employer' && role !== rf) return false;
    if (!q) return true;
    return [u.name, u.email, u.role, u.city, u.district].some(v => String(v || '').toLowerCase().includes(q));
  });
  ul.innerHTML = filtered.length === 0
    ? `<div class="empty-state"><i class="fas fa-users"></i><p>No matching users found.</p></div>`
    : `<div class="table-scroll"><table class="data-table"><thead><tr><th>Name</th><th>Role</th><th>Email</th><th>Masked Phone</th><th>Verified</th><th>Rating</th></tr></thead><tbody>
      ${filtered.map(u => `<tr>
        <td><b>${escapeHtml(u.name)}</b></td>
        <td><span class="status-badge accepted">${escapeHtml(u.role)}</span></td>
        <td>${escapeHtml(u.email)}</td>
        <td>${escapeHtml(u.mobile)}</td>
        <td><span class="status-badge ${u.otpVerified ? 'accepted' : 'pending'}">${u.otpVerified ? 'OTP Verified' : 'Pending'}</span></td>
        <td>${u.avgRating ? `${u.avgRating}/5 (${u.ratingCount})` : '-'}</td>
      </tr>`).join('')}
    </tbody></table></div>`;
}

function renderAdminReports() {
  const rl = document.getElementById('adminReportsList');
  if (!rl) return;
  const q = (document.getElementById('adminReportSearch')?.value || '').trim().toLowerCase();
  const sf = ADMIN_STATE.reportFilter;
  const filtered = (ADMIN_STATE.reports || []).filter(r => {
    if (sf !== 'all' && r.status !== sf) return false;
    if (!q) return true;
    return [r.category, r.reporter_email, r.reported_email, r.description, r.status].some(v => String(v || '').toLowerCase().includes(q));
  });
  rl.innerHTML = filtered.length === 0
    ? `<div class="empty-state"><i class="fas fa-shield-check"></i><p>No matching misuse reports.</p></div>`
    : `<div class="table-scroll"><table class="data-table"><thead><tr><th>Category</th><th>Reporter</th><th>Reported</th><th>Details</th><th>Status</th><th>Action</th></tr></thead><tbody>
      ${filtered.map(r => `<tr>
        <td><b>${escapeHtml(r.category)}</b></td>
        <td>${escapeHtml(r.reporter_email)}</td>
        <td>${escapeHtml(r.reported_email)}</td>
        <td>${escapeHtml(r.description)}</td>
        <td><span class="status-badge ${r.status === 'resolved' ? 'accepted' : 'pending'}">${escapeHtml(r.status)}</span></td>
        <td>${r.status === 'open'
          ? `<button type="button" class="btn-sm success" onclick="resolveAdminReport(${r.id}, 'resolved')">Resolve</button>`
          : `<button type="button" class="btn-sm ghost" onclick="resolveAdminReport(${r.id}, 'open')">Reopen</button>`}</td>
      </tr>`).join('')}
    </tbody></table></div>`;
}

function renderAdminAudit() {
  const al = document.getElementById('adminAuditList');
  const recentEl = document.getElementById('adminRecentAudit');
  const q = (document.getElementById('adminAuditSearch')?.value || '').trim().toLowerCase();
  const af = ADMIN_STATE.auditFilter;
  const allLogs = ADMIN_STATE.auditLogs || [];
  const filtered = allLogs.filter(l => {
    if (af === 'ok' && l.status !== 'ok') return false;
    if (af === 'denied' && l.status === 'ok') return false;
    if (!q) return true;
    return [l.action, l.actor_email, l.actor_role, l.status, l.target_type, l.target_id].some(v => String(v || '').toLowerCase().includes(q));
  });
  const makeTable = (rows) => rows.length === 0
    ? `<div class="empty-state"><i class="fas fa-clipboard-list"></i><p>No matching audit logs.</p></div>`
    : `<div class="table-scroll"><table class="data-table"><thead><tr><th>Time</th><th>Action</th><th>Actor</th><th>Role</th><th>Status</th><th>Target</th></tr></thead><tbody>
      ${rows.map(l => `<tr>
        <td>${formatTimestamp(l.created_at)}</td>
        <td><code>${escapeHtml(l.action)}</code></td>
        <td>${escapeHtml(l.actor_email || '-')}</td>
        <td>${escapeHtml(l.actor_role || '-')}</td>
        <td><span class="status-badge ${l.status === 'ok' ? 'accepted' : 'rejected'}">${escapeHtml(l.status)}</span></td>
        <td>${escapeHtml((l.target_type || '') + ' ' + (l.target_id || ''))}</td>
      </tr>`).join('')}
    </tbody></table></div>`;
  if (al) al.innerHTML = makeTable(filtered);
  if (recentEl) recentEl.innerHTML = makeTable(allLogs.slice(0, 6));
}

function exportAdminCsv(kind) {
  const csvEsc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  let rows = [];
  let filename = `workconnect_${kind}.csv`;
  if (kind === 'users') {
    rows = [['Name', 'Role', 'Email', 'Masked Phone', 'OTP Verified', 'Rating', 'Reviews']];
    (ADMIN_STATE.users || []).forEach(u => rows.push([u.name, u.role, u.email, u.mobile, u.otpVerified ? 'Yes' : 'No', u.avgRating ?? '', u.ratingCount ?? 0]));
  } else if (kind === 'reports') {
    rows = [['ID', 'Category', 'Reporter', 'Reported', 'Details', 'Status']];
    (ADMIN_STATE.reports || []).forEach(r => rows.push([r.id, r.category, r.reporter_email, r.reported_email, r.description, r.status]));
  } else if (kind === 'audit') {
    rows = [['Time', 'Action', 'Actor', 'Role', 'Status', 'Target Type', 'Target ID']];
    (ADMIN_STATE.auditLogs || []).forEach(l => rows.push([formatTimestamp(l.created_at), l.action, l.actor_email, l.actor_role, l.status, l.target_type, l.target_id]));
  }
  const csv = rows.map(r => r.map(csvEsc).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  toast(`Exported ${filename}`, 'success');
}

async function initAdminDashboard() {
  const user = getCurrentUser(); if (!user) return;
  if ((user.role || user.profession) !== 'admin') { redirectDashboard(user); return; }
  setText('adminName', (user.name || 'Admin').split(' ')[0]);
  setText('adminAvatar', (user.name || 'A').charAt(0).toUpperCase());
  await syncAdminDashboard();
}

async function syncAdminDashboard() {
  const user = getCurrentUser(); if (!user) return;
  try {
    const data = await apiRequest('GET', `/admin/overview?email=${encodeURIComponent(user.email)}`);
    const s = data.stats || {};
    ADMIN_STATE.stats = s;
    ADMIN_STATE.users = data.users || [];
    ADMIN_STATE.reports = data.reports || [];
    ADMIN_STATE.auditLogs = data.auditLogs || [];
    ADMIN_STATE.benchmark = data.benchmark || null;

    setText('aStatUsers', s.totalUsers ?? 0);
    setText('aStatWorkers', s.workers ?? 0);
    setText('aStatEmployers', s.employers ?? 0);
    setText('aStatReports', s.openReports ?? 0);
    setText('aStatAudit', s.auditEvents ?? 0);
    setText('aStatPaid', formatMoney(s.totalPaid ?? 0));

    const badge = document.getElementById('adminReportsNavBadge');
    if (badge) {
      const openCount = Number(s.openReports || 0);
      badge.textContent = String(openCount);
      badge.style.display = openCount > 0 ? 'inline-flex' : 'none';
    }
    setText('adminLastSync', `Last synced: ${new Date().toLocaleTimeString('en-IN')}`);

    renderAdminHealthBars();
    renderAdminUsers();
    renderAdminReports();
    renderAdminAudit();
    const bv = document.getElementById('adminBenchmarkView');
    if (bv && data.benchmark) bv.innerHTML = renderBenchmarkHtml(data.benchmark);
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function resolveAdminReport(id, status) {
  const user = getCurrentUser(); if (!user) return;
  try {
    const res = await apiRequest('PATCH', `/reports/${id}`, { status, adminEmail: user.email, resolutionNote: 'Reviewed by admin' });
    toast(res.message || 'Report updated', 'success');
    await syncAdminDashboard();
  } catch (err) {
    toast(err.message, 'error');
  }
}

// ============================================
// FIRST-RUN 5-STEP ONBOARDING TOUR (REPLAYABLE)
// ============================================
let onboardingStep = 0;

function getOnboardingSteps() {
  const isManager = document.body.classList.contains('manager-theme');
  const icons = ['fa-language', 'fa-user-check', isManager ? 'fa-ranking-star' : 'fa-location-arrow', 'fa-shield-alt', 'fa-qrcode'];
  const keys = isManager
    ? [['onb_m1_t', 'onb_m1_d'], ['onb_m2_t', 'onb_m2_d'], ['onb_m3_t', 'onb_m3_d'], ['onb_m4_t', 'onb_m4_d'], ['onb_m5_t', 'onb_m5_d']]
    : [['onb1_t', 'onb1_d'], ['onb2_t', 'onb2_d'], ['onb3_t', 'onb3_d'], ['onb4_t', 'onb4_d'], ['onb5_t', 'onb5_d']];
  return keys.map(([tk, dk], i) => ({ icon: icons[i], titleKey: tk, descKey: dk }));
}

function openOnboarding(step = 0) {
  onboardingStep = Math.max(0, Math.min(4, step));
  renderOnboardingModal();
}

function closeOnboarding(markDone = true) {
  if (markDone) localStorage.setItem('wc_onboarding_done', '1');
  document.getElementById('onboardingModal')?.remove();
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
}

function nextOnboardingStep() {
  const steps = getOnboardingSteps();
  if (onboardingStep >= steps.length - 1) {
    closeOnboarding(true);
    return;
  }
  onboardingStep++;
  renderOnboardingModal();
  if (voiceAutoRead) speakOnboardingStep();
}

function prevOnboardingStep() {
  if (onboardingStep > 0) {
    onboardingStep--;
    renderOnboardingModal();
    if (voiceAutoRead) speakOnboardingStep();
  }
}

function speakOnboardingStep() {
  const steps = getOnboardingSteps();
  const s = steps[onboardingStep];
  if (!s) return;
  speakText(`${t(s.titleKey)}. ${t(s.descKey)}`, currentLang);
}

function renderOnboardingModal() {
  const steps = getOnboardingSteps();
  const s = steps[onboardingStep] || steps[0];
  const stepText = t('onb_step_of', 'Step {cur} of {total}')
    .replace('{cur}', String(onboardingStep + 1))
    .replace('{total}', String(steps.length));
  const isLast = onboardingStep === steps.length - 1;
  const dots = steps.map((_, i) => `<span class="onb-dot ${i === onboardingStep ? 'active' : ''}" aria-hidden="true"></span>`).join('');

  let modal = document.getElementById('onboardingModal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'onboardingModal';
    modal.className = 'modal-overlay onboarding-overlay';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'onboardingStepTitle');
    modal.addEventListener('click', (e) => { if (e.target === modal) closeOnboarding(true); });
    document.body.appendChild(modal);
  }
  modal.innerHTML = `
    <div class="auth-card glass onboarding-card">
      <button type="button" class="close-btn" aria-label="${escapeHtml(t('onb_skip', 'Skip'))}" onclick="closeOnboarding(true)"><i class="fas fa-times"></i></button>
      <div class="onb-top-row">
        <span class="onb-badge"><i class="fas fa-compass"></i> ${escapeHtml(t('onb_title', 'Quick Guide'))}</span>
        <span class="onb-count">${escapeHtml(stepText)}</span>
      </div>
      <div class="onb-icon-circle" aria-hidden="true"><i class="fas ${s.icon}"></i></div>
      <h2 id="onboardingStepTitle" class="onb-title">${escapeHtml(t(s.titleKey))}</h2>
      <p class="onb-desc">${escapeHtml(t(s.descKey))}</p>
      <div class="onb-lang-pills" role="group" aria-label="Language">
        <button type="button" class="btn-sm ${currentLang === 'en' ? 'primary' : 'ghost'}" onclick="setLanguage('en')">English</button>
        <button type="button" class="btn-sm ${currentLang === 'te' ? 'primary' : 'ghost'}" onclick="setLanguage('te')">తెలుగు</button>
        <button type="button" class="btn-sm ${currentLang === 'hi' ? 'primary' : 'ghost'}" onclick="setLanguage('hi')">हिन्दी</button>
      </div>
      <div class="onb-dots">${dots}</div>
      <div class="onb-actions">
        <button type="button" class="btn-outline" onclick="speakOnboardingStep()"><i class="fas fa-volume-up"></i> ${escapeHtml(t('onb_read', 'Read Aloud'))}</button>
        <div class="onb-nav-btns">
          ${onboardingStep > 0 ? `<button type="button" class="btn-outline" onclick="prevOnboardingStep()">${escapeHtml(t('onb_prev', 'Back'))}</button>` : `<button type="button" class="btn-outline" onclick="closeOnboarding(true)">${escapeHtml(t('onb_skip', 'Skip'))}</button>`}
          <button type="button" class="btn-primary" onclick="nextOnboardingStep()">${escapeHtml(isLast ? t('onb_finish', 'Start Using App') : t('onb_next', 'Next'))}</button>
        </div>
      </div>
    </div>`;
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && document.getElementById('onboardingModal')) closeOnboarding(true);
});

// Auto-launch once on first dashboard visit
window.addEventListener('DOMContentLoaded', () => {
  if (document.body.classList.contains('worker-theme') || document.body.classList.contains('manager-theme')) {
    if (!localStorage.getItem('wc_onboarding_done')) {
      setTimeout(() => openOnboarding(0), 650);
    }
  }
});
