"""
Hand-written domain knowledge.

Everything here is matched against text produced by nlp.normalize(),
so write keywords in their normalised form: singular ("project", not
"projects"), second person, lowercase.

Edit this file when the resume changes (new company, project or tech).
"""


# ============================================================
# INTENT KEYWORDS
#
# A keyword hit is strong evidence for an intent even when the
# sentence looks nothing like the training patterns
# ("linkedin?", "MIT manipal?", "tell me about amdox").
#
# weight 1.0 = unambiguous, 0.5 = suggestive
# ============================================================

INTENT_KEYWORDS = {

    "greeting": {
        "hi": 1.0, "hello": 1.0, "good morning": 1.0,
        "good afternoon": 1.0, "good evening": 1.0, "namaste": 1.0,
        "introduce": 1.0, "introduction": 1.0, "who are you": 1.0,
        "about yourself": 1.0, "tell me about you": 1.0,
    },

    "skills": {
        "skill": 1.0, "tech stack": 1.0, "stack": 0.5,
        "technology": 0.5, "tech": 0.5, "language": 0.5,
        "programming": 0.5, "tool": 0.5, "framework": 0.5,
    },

    "experience": {
        "exelon": 1.0, "work experience": 1.0, "experience": 0.5,
        "job": 1.0, "employment": 1.0, "employer": 1.0,
        "company": 1.0, "career": 1.0, "worked": 0.5,
        "professional": 0.5, "years": 0.5, "currently work": 1.0,
    },

    "internships": {
        "intern": 1.0, "internship": 1.0, "amdox": 1.0,
        "airender": 1.0,
    },

    "education": {
        "education": 1.0, "study": 1.0, "studied": 1.0,
        "studying": 1.0, "degree": 1.0, "college": 1.0,
        "university": 1.0, "mca": 1.0, "bca": 1.0, "manipal": 1.0,
        "graduate": 1.0, "graduated": 1.0, "graduation": 1.0,
        "qualification": 1.0, "academic": 1.0, "masters": 1.0,
        "bachelor": 1.0, "school": 1.0,
    },

    "projects": {
        "project": 1.0, "portfolio": 0.5, "built": 0.5,
        "made": 0.5, "created": 0.5, "developed": 0.5,
    },

    "web_development": {
        "website": 1.0, "web development": 1.0, "web app": 1.0,
        "web application": 1.0, "ecommerce": 1.0, "landing page": 1.0,
        "web": 0.5,
    },

    "frontend": {
        "frontend": 1.0, "ui": 1.0, "user interface": 1.0,
        "ux": 0.5, "responsive": 0.5,
    },

    "backend": {
        "backend": 1.0, "server": 1.0, "server side": 1.0,
        "database": 1.0, "api": 1.0, "rest": 0.5, "sql": 0.5,
    },

    "mobile": {
        "mobile": 1.0, "android": 1.0, "ios": 1.0, "app": 0.5,
        "play store": 1.0, "app store": 1.0, "phone app": 1.0,
    },

    "ai_ml": {
        "ai": 1.0, "machine learning": 1.0, "ml": 1.0,
        "artificial intelligence": 1.0, "chatbot": 1.0,
        "generative": 1.0, "llm": 1.0, "deep learning": 1.0,
        "neural": 1.0, "bot": 0.5,
    },

    "resume": {
        "resume": 1.0, "pdf": 1.0, "download": 0.5,
    },

    "contact": {
        "contact": 1.0, "reach": 1.0, "email": 1.0, "mail": 1.0,
        "linkedin": 1.0, "github": 1.0, "hire": 1.0,
        "in touch": 1.0, "phone number": 1.0, "connect": 1.0,
        "social": 0.5, "message you": 1.0,
    },
}


# ============================================================
# PROJECT NAMES
#
# Matched with spaces/punctuation removed, so "health stream",
# "HealthStream" and "health-stream" all become "healthstream".
# ============================================================

PROJECT_ALIASES = {
    "healthstream": ["healthstream"],
    "vehicle_servicing": ["vehicleservicing", "vehicleservice",
                          "vehicleservicingapp", "vehicleserviceapp"],
    "skin_saviour": ["skinsaviour", "skinsavior"],
    "chat_on": ["chaton", "chatonapp"],
    "lost_found": ["lostandfound", "lostfound"],
    "agri_mart": ["agrimart"],
    "fastmech": ["fastmech"],
}


PROJECT_DISPLAY = {
    "healthstream": "HealthStream",
    "vehicle_servicing": "the Vehicle Servicing app",
    "skin_saviour": "Skin Saviour",
    "chat_on": "Chat On",
    "lost_found": "the Lost & Found platform",
    "agri_mart": "Agri Mart",
    "fastmech": "FastMech",
}


# ============================================================
# TECHNOLOGY CATALOGUE
#
# canonical display name -> aliases (as produced by nlp.tokenize,
# i.e. "vue.js" has already become "vue", "next.js" -> "nextjs").
#
# Lets the bot answer "Does he know X?" with a direct yes/no.
# Whether Shubhank knows a technology is NOT decided here: it is
# looked up in resume_data.json, so the answer can never claim a
# skill the resume doesn't list.
# ============================================================

TECHNOLOGIES = {
    # --- on the resume ---
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript", "ts"],
    "Vue 3": ["vue", "vue3", "vuejs"],
    "Nuxt 3": ["nuxt", "nuxt3", "nuxtjs"],
    "React": ["react", "reactjs"],
    "Next.js": ["nextjs", "next"],
    "Vuetify": ["vuetify"],
    "PrimeVue": ["primevue"],
    "React Native": ["react native", "reactnative", "rn"],
    "Expo": ["expo"],
    "Node.js": ["nodejs", "node"],
    "Express": ["express", "expressjs"],
    "Firebase": ["firebase", "firestore"],
    "PostgreSQL": ["postgresql", "postgres", "psql"],
    "Prisma": ["prisma"],
    "REST API": ["rest api", "rest", "restful"],
    "FlutterFlow": ["flutterflow"],
    "Android Studio": ["android studio"],
    "Cloudinary": ["cloudinary"],

    # --- commonly asked, not on the resume ---
    "Python": ["python"],
    "Java": ["java"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift"],
    "Flutter": ["flutter"],
    "Angular": ["angular", "angularjs"],
    "Svelte": ["svelte"],
    "Tailwind CSS": ["tailwind", "tailwindcss"],
    "Bootstrap": ["bootstrap"],
    "Redux": ["redux"],
    "GraphQL": ["graphql"],
    "MongoDB": ["mongodb", "mongo"],
    "MySQL": ["mysql"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "PHP": ["php"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp"],
    "Go": ["golang"],
    "Rust": ["rust"],
    "Git": ["git"],
}


# Aliases that are also ordinary English words. These only count as a
# technology mention when the question is clearly about tech
# ("does he know go", "experience with rest") and not e.g.
# "what's next" or "tell me the rest".
AMBIGUOUS_TECH_ALIASES = {"next", "rest", "node", "expo", "express",
                          "swift", "rust", "go", "git", "js", "ts", "rn",
                          "flask", "java"}
