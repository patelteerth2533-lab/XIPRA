from django.core.management.base import BaseCommand
from django.utils.text import slugify
from apps.accounts.models import User, UserProfile, UserRole
from apps.admin_ops.models import SystemSetting
from apps.ai_engine.models import AIPromptTemplate, AISettingsConfig
from apps.questions.models import Question, QuestionAnswer, QuestionCategory
from apps.subscriptions.models import SubscriptionPlan, UserSubscription
from apps.taxonomy.models import CareerField, ExperienceLevel, Industry, JobRole, Language

INDUSTRIES_SEED = [
    ("Information Technology", "server", [("IT Infrastructure & Cloud", [("Cloud Administrator", ["AWS", "Linux", "Networking", "IAM"]), ("IT Support Specialist", ["Troubleshooting", "Active Directory", "Ticketing"])])]),
    ("Software Development", "code", [("Web & Backend Engineering", [("Frontend Developer", ["React", "JavaScript", "HTML", "CSS", "Accessibility"]), ("Backend Developer", ["Python", "Django", "PostgreSQL", "REST API", "Redis"]), ("Full Stack Developer", ["React", "Python", "Django", "PostgreSQL", "Docker"]), ("Python Developer", ["Python", "Django", "Celery", "Testing"]), ("Java Developer", ["Java", "Spring Boot", "SQL", "Microservices"]), ("Software Engineer", ["Data Structures", "Algorithms", "System Design", "Git"]), ("Software Tester", ["QA Automation", "Pytest", "Selenium", "API Testing"])])]),
    ("Web Development", "globe", [("Modern Web Architecture", [("React Developer", ["React", "State Management", "Tailwind CSS"]), ("WordPress & CMS Developer", ["PHP", "HTML", "CSS", "SEO"])])]),
    ("Mobile Application Development", "smartphone", [("Cross-Platform & Native Mobile", [("Flutter Developer", ["Flutter", "Dart", "REST API"]), ("Android Developer", ["Kotlin", "Jetpack Compose", "Android SDK"]), ("iOS Developer", ["Swift", "SwiftUI", "CoreData"])])]),
    ("Digital Marketing", "megaphone", [("Growth & Performance Marketing", [("SEO Specialist", ["Technical SEO", "Keyword Research", "Google Search Console"]), ("Social Media Manager", ["Content Strategy", "Analytics", "Community Management"]), ("PPC Specialist", ["Google Ads", "Meta Ads", "ROAS Optimization"]), ("Content Marketer", ["Copywriting", "Funnel Strategy", "Email Marketing"]), ("Digital Marketing Executive", ["SEO", "Google Analytics", "Campaign Management"])])]),
    ("Graphic Designing", "palette", [("Brand & Visual Communication", [("Graphic Designer", ["Typography", "Adobe Illustrator", "Photoshop", "Layout"]), ("UI Designer", ["Design Systems", "Figma", "Color Contrast"]), ("Visual Designer", ["Brand Identity", "Motion Graphics", "Print Media"]), ("Brand Designer", ["Brand Strategy", "Logo Design", "Guidelines"])])]),
    ("UI/UX Designing", "layout", [("Product Design & Research", [("UX Researcher", ["User Interviews", "Usability Testing", "Information Architecture"]), ("Product Designer", ["Figma", "Wireframing", "Prototyping", "Accessibility"])])]),
    ("Data Science", "bar-chart", [("Analytics & Statistical Modeling", [("Data Analyst", ["SQL", "Excel", "Tableau", "Statistics"]), ("Data Scientist", ["Python", "Pandas", "Statistical Modeling", "Experimentation"])])]),
    ("Artificial Intelligence", "cpu", [("Applied AI & LLM Systems", [("AI Engineer", ["LLM APIs", "Prompt Engineering", "RAG", "Python"]), ("NLP Specialist", ["Transformers", "Evaluation", "Tokenization"])])]),
    ("Machine Learning", "brain", [("ML Engineering & MLOps", [("Machine Learning Engineer", ["Scikit-learn", "PyTorch", "Feature Engineering", "MLOps"])])]),
    ("Cybersecurity", "shield", [("Security Operations & AppSec", [("SOC Analyst", ["SIEM", "Incident Response", "Threat Hunting"]), ("Application Security Engineer", ["OWASP Top 10", "Authentication", "Penetration Testing"])])]),
    ("Networking", "network", [("Enterprise & Cloud Networking", [("Network Engineer", ["TCP/IP", "Routing & Switching", "Firewalls", "DNS"])])]),
    ("Finance and Accounting", "dollar-sign", [("Corporate Finance & Audit", [("Chartered Accountant / CPA", ["Financial Reporting", "IFRS", "Taxation", "Audit"]), ("Financial Analyst", ["Financial Modeling", "Valuation", "Excel", "Forecasting"])])]),
    ("Human Resources", "users", [("Talent & People Operations", [("HR Generalist", ["Onboarding", "Compliance", "Employee Relations"]), ("Technical Recruiter", ["Sourcing", "Structured Interviewing", "ATS"])])]),
    ("Sales and Marketing", "trending-up", [("B2B & Enterprise Revenue", [("Account Executive", ["Discovery Calls", "Pipeline Management", "Negotiation"]), ("Business Development Manager", ["Lead Generation", "CRM", "Client Pitching"])])]),
    ("Business Management", "briefcase", [("Strategy & General Management", [("Product Manager", ["Roadmapping", "Prioritization", "KPIs"]), ("Business Analyst", ["Requirements Gathering", "Process Mapping", "Stakeholder Management"])])]),
    ("Engineering", "wrench", [("Core Mechanical, Civil & Electrical", [("Mechanical Engineer", ["CAD", "Thermodynamics", "Manufacturing"]), ("Civil Engineer", ["Structural Analysis", "AutoCAD", "Site Management"])])]),
    ("Healthcare", "heart-pulse", [("Clinical & Health Administration", [("Healthcare Administrator", ["HIPAA Compliance", "Patient Operations", "Scheduling"]), ("Registered Nurse", ["Triage", "Patient Care", "Clinical Documentation"])])]),
    ("Education", "book-open", [("Teaching & Academic Leadership", [("Instructional Designer", ["Curriculum Design", "LMS", "Assessment"]), ("Academic Lecturer", ["Pedagogy", "Student Engagement", "Research"])])]),
    ("Customer Support", "headphones", [("Customer Experience & Success", [("Customer Support Specialist", ["SLA Management", "De-escalation", "CRM"]), ("Customer Success Manager", ["Retention", "Onboarding", "QBRs"])])]),
    ("Operations and Logistics", "truck", [("Supply Chain & Fulfillment", [("Supply Chain Analyst", ["Inventory Optimization", "Forecasting", "ERP"]), ("Operations Manager", ["Lean Six Sigma", "KPIs", "Vendor Management"])])]),
    ("Banking", "landmark", [("Retail, Commercial & Investment Banking", [("Relationship Manager", ["Credit Assessment", "Wealth Advisory", "KYC/AML"]), ("Investment Banking Analyst", ["DCF Modeling", "M&A", "Capital Markets"])])]),
    ("Hospitality", "coffee", [("Hotel & Guest Operations", [("Hotel Operations Manager", ["Guest Experience", "Revenue Management", "Housekeeping SOPs"])])]),
    ("Legal Services", "scale", [("Corporate & Compliance Law", [("Corporate Legal Associate", ["Contract Drafting", "Due Diligence", "Regulatory Compliance"])])]),
    ("Other Industries", "layers", [("Cross-Industry Professional Roles", [("General Professional", ["Communication", "Time Management", "Problem Solving"])])]),
]


class Command(BaseCommand):
    help = "Seed roles, languages, experience levels, categories, 25+ industries, subscription plans, and starter questions."

    def add_arguments(self, parser):
        parser.add_argument("--with-demo-accounts", action="store_true", help="Create demo Super Admin & Candidate accounts for local testing.")

    def handle(self, *args, **options):
        # 1. Roles
        roles_data = [
            (UserRole.NORMAL_USER, "Normal User", "Standard candidate account"),
            (UserRole.PREMIUM_USER, "Premium User", "Paid subscriber with expanded quotas"),
            (UserRole.ADMIN, "Admin", "Platform administrator"),
            (UserRole.SUPER_ADMIN, "Super Admin", "Full platform & security administrator"),
        ]
        for code, name, desc in roles_data:
            UserRole.objects.get_or_create(code=code, defaults={"name": name, "description": desc})

        # 2. Languages
        languages = [
            ("en", "English", "English", "Write crisp professional English.", True),
            ("hi", "Hindi", "हिन्दी", "Write explanations in Hindi (Devanagari), but keep technical, software, and industry keywords in English.", False),
            ("gu", "Gujarati", "ગુજરાતી", "Write explanations in Gujarati, while keeping core technical terms in English.", False),
            ("hinglish", "Hinglish", "Hinglish", "Write in natural conversational Hinglish (Latin script) while keeping technical keywords in English.", False),
        ]
        for code, name, native, hint, is_def in languages:
            Language.objects.update_or_create(
                code=code,
                defaults={"name": name, "native_name": native, "ai_instruction_hint": hint, "is_default": is_def, "is_active": True},
            )

        # 3. Experience Levels
        levels = [
            ("STUDENT", "Student", 0, 0, 1),
            ("FRESHER", "Fresher", 0, 1, 2),
            ("ENTRY", "Entry Level", 1, 2, 3),
            ("INTERMEDIATE", "Intermediate", 2, 5, 4),
            ("EXPERIENCED", "Experienced", 5, 8, 5),
            ("SENIOR", "Senior Level", 8, None, 6),
        ]
        for code, name, min_y, max_y, order in levels:
            ExperienceLevel.objects.update_or_create(
                code=code,
                defaults={"name": name, "min_years": min_y, "max_years": max_y, "display_order": order, "is_active": True},
            )

        # 4. Question Categories
        categories = [
            ("TECHNICAL", "Technical", "Role-specific technical knowledge and concepts"),
            ("THEORETICAL", "Theoretical", "Core fundamentals and principles"),
            ("PRACTICAL", "Practical", "Hands-on execution and workflow tasks"),
            ("SCENARIO_BASED", "Scenario Based", "Real-world situational problem solving"),
            ("PROJECT_BASED", "Project Based", "Deep-dive questions on past projects"),
            ("PROBLEM_SOLVING", "Problem Solving", "Analytical reasoning and debugging"),
            ("BEHAVIORAL", "Behavioral", "STAR-method behavioral competencies"),
            ("HR", "HR", "Culture fit, career motivation, and compensation"),
            ("COMMUNICATION", "Communication", "Stakeholder alignment and clarity"),
            ("INDUSTRY_SPECIFIC", "Industry Specific", "Regulations, standards, and sector trends"),
        ]
        for code, name, desc in categories:
            QuestionCategory.objects.update_or_create(
                code=code,
                defaults={"name": name, "description": desc, "is_active": True},
            )

        # 5. Subscription Plans (Configurable generous Phase 5 limits)
        free_plan, _ = SubscriptionPlan.objects.update_or_create(
            code="FREE",
            defaults={
                "name": "Free Plan",
                "description": "Generous free access across all industries, languages, resume checks, and mock tests.",
                "price_monthly": 0,
                "price_yearly": 0,
                "daily_practice_limit": 300,
                "daily_ai_question_limit": 50,
                "monthly_ai_question_limit": 1500,
                "max_questions_per_request": 50,
                "monthly_mock_test_limit": 30,
                "monthly_resume_analysis_limit": 10,
                "monthly_ai_interview_limit": 10,
                "max_saved_questions": 500,
                "max_bookmarks": 500,
                "max_learning_roadmaps": 10,
                "allow_advanced_resume_analysis": False,
                "allow_written_ai_evaluation": True,
                "allow_advanced_analytics": False,
                "allow_ai_interview_simulation": False,
                "priority_ai_processing": False,
                "is_active": True,
            },
        )
        SubscriptionPlan.objects.update_or_create(
            code="PREMIUM_PRO",
            defaults={
                "name": "Premium Pro",
                "description": "High-scale AI generation, 500 monthly mock tests, deep resume analytics, and priority AI processing.",
                "price_monthly": 19,
                "price_yearly": 180,
                "daily_practice_limit": 5000,
                "daily_ai_question_limit": 1000,
                "monthly_ai_question_limit": 30000,
                "max_questions_per_request": 200,
                "monthly_mock_test_limit": 500,
                "monthly_resume_analysis_limit": 200,
                "monthly_ai_interview_limit": 200,
                "max_saved_questions": 10000,
                "max_bookmarks": 10000,
                "max_learning_roadmaps": -1,
                "allow_advanced_resume_analysis": True,
                "allow_written_ai_evaluation": True,
                "allow_advanced_analytics": True,
                "allow_ai_interview_simulation": True,
                "priority_ai_processing": True,
                "is_active": True,
            },
        )

        # 6. 25 Industries -> Fields -> Job Roles
        for idx, (ind_name, icon, fields) in enumerate(INDUSTRIES_SEED, start=1):
            ind, _ = Industry.objects.update_or_create(
                slug=slugify(ind_name),
                defaults={"name": ind_name, "icon": icon, "display_order": idx, "is_active": True},
            )
            for field_name, roles in fields:
                cf, _ = CareerField.objects.update_or_create(
                    industry=ind,
                    slug=slugify(field_name),
                    defaults={"name": field_name, "is_active": True},
                )
                for role_name, skills in roles:
                    JobRole.objects.update_or_create(
                        career_field=cf,
                        slug=slugify(role_name),
                        defaults={"name": role_name, "typical_skills": skills, "is_active": True},
                    )

        # 7. Default System & AI Settings
        SystemSetting.objects.get_or_create(
            key="platform_branding",
            defaults={"value_json": {"name": "XIPRA AI Interview Preparation Platform", "tagline": "One Platform. Every Career. Every Industry."}, "is_public": True},
        )
        AISettingsConfig.objects.get_or_create(
            provider="openai",
            defaults={"default_model": "gpt-4o-mini", "advanced_model": "gpt-4o", "max_retries": 3, "timeout_seconds": 60, "is_active": True},
        )
        AIPromptTemplate.objects.get_or_create(
            key="question_generation_multilingual",
            defaults={
                "name": "Beginner-Friendly Multilingual Interview Question Generator",
                "feature": "QUESTION_GEN",
                "system_prompt": (
                    "Original interview questions MUST always be in simple English. "
                    "Question explanation, simple answer, and real-life example must be written naturally in the user's selected language "
                    "(English, Hindi/Hinglish, or Gujarati) while keeping technical keywords in English. "
                    "Always include a separate English interview-ready answer."
                ),
                "model_name": "gpt-4o-mini",
                "temperature": 0.35,
            },
        )

        # 8. Starter Beginner-Friendly & Multi-Industry Questions (with English, Hindi/Hinglish & Gujarati)
        en = Language.objects.get(code="en")
        fresher = ExperienceLevel.objects.get(code="FRESHER")
        inter = ExperienceLevel.objects.get(code="INTERMEDIATE")
        tech_cat = QuestionCategory.objects.get(code="TECHNICAL")
        scen_cat = QuestionCategory.objects.get(code="SCENARIO_BASED")

        beginner_multilingual = [
            {
                "role": "Frontend Developer",
                "tech": "React",
                "topic": "React Fundamentals",
                "diff": "EASY",
                "title": "What is React?",
                "interview_en": "React is a JavaScript library used to build fast, interactive user interfaces using small, reusable components.",
                "en": {
                    "question_explanation": "The interviewer wants to check if you know what React does and why developers use it.",
                    "simple_answer": "React is a JavaScript library used to build user interfaces. It helps developers create reusable components so websites are easier to build and update.",
                    "real_life_example": "Think of React like LEGO blocks: you build small blocks like a Header, Card, or Button once and reuse them on every page.",
                    "important_points": ["React is a JavaScript library, not a full backend framework.", "It uses reusable components.", "It makes updating the UI fast and organized."],
                },
                "hi": {
                    "question_explanation": "React kya hai aur website banane ke liye iska use kyon kiya jata hai?",
                    "simple_answer": "React ek JavaScript library hai. Iska use website ka user interface banane ke liye hota hai. Iski help se hum website ko chhote-chhote reusable components mein divide kar sakte hain.",
                    "real_life_example": "Jaise LEGO blocks ko jodkar alag-alag cheezein banayi jati hain, waise hi React mein ek baar Button ya Navbar component banakar poori website mein baar-baar use kar sakte hain.",
                    "important_points": ["React ek JavaScript library hai.", "Website ko chhote reusable components mein todta hai.", "UI fast update hota hai."],
                },
                "gu": {
                    "question_explanation": "React શું છે અને website બનાવવા માટે તેનો ઉપયોગ શા માટે થાય છે?",
                    "simple_answer": "React એ JavaScript library છે. તેનો ઉપયોગ website નું user interface બનાવવા માટે થાય છે. તેની મદદથી આપણે website ને નાના અને ફરીથી ઉપયોગ કરી શકાય એવા components માં વહેંચી શકીએ છીએ.",
                    "real_life_example": "જેમ LEGO ના નાના ટુકડા જોડીને અલગ-અલગ વસ્તુઓ બનાવી શકાય છે, તેમ React માં એકવાર Button કે Navbar component બનાવીને દરેક page પર ફરીથી વાપરી શકાય છે.",
                    "important_points": ["React એ JavaScript library છે.", "Reusable components થી code સરળ અને સ્વચ્છ રહે છે.", "User interface ઝડપથી update થાય છે."],
                },
                "code": "function WelcomeButton() {\n  return <button>Start Learning</button>;\n}",
                "mcq": [
                    {"key": "A", "text": "A JavaScript library for building reusable user interfaces", "is_correct": True},
                    {"key": "B", "text": "A SQL database server", "is_correct": False},
                    {"key": "C", "text": "An operating system kernel", "is_correct": False},
                    {"key": "D", "text": "A Python web server", "is_correct": False},
                ],
            },
            {
                "role": "Frontend Developer",
                "tech": "React",
                "topic": "React Components",
                "diff": "EASY",
                "title": "What is the use of React components?",
                "interview_en": "React components split a web page into independent, reusable UI pieces with their own structure and logic, making code easier to test and maintain.",
                "en": {
                    "question_explanation": "Why do we break a webpage into components in React?",
                    "simple_answer": "Components let you break a large webpage into small, reusable parts like a header, search bar, or product card.",
                    "real_life_example": "On an e-commerce website, the same Product Card component displays hundreds of products without rewriting the code.",
                    "important_points": ["Reusable UI building blocks.", "Easier to fix bugs in one place.", "Keeps large projects organized."],
                },
                "hi": {
                    "question_explanation": "React mein components ka use kyon kiya jata hai?",
                    "simple_answer": "React components ki help se hum bade webpage ko chhote, independent aur reusable parts mein baant sakte hain—jaise Navbar, Footer, ya Product Card.",
                    "real_life_example": "Ek shopping website par hazaron products hote hain, par un sabko dikhane ke liye ek hi Product Card component baar-baar use hota hai.",
                    "important_points": ["Code repeat nahi karna padta.", "Har component apna kaam alag se sambhalta hai.", "Debugging aasaan hoti hai."],
                },
                "gu": {
                    "question_explanation": "React માં components નો ઉપયોગ શા માટે થાય છે?",
                    "simple_answer": "React components ની મદદથી આપણે મોટા webpage ને Navbar, Footer અથવા Product Card જેવા નાના અને reusable ભાગોમાં વહેંચી શકીએ છીએ.",
                    "real_life_example": "Shopping website પર હજારો products હોય છે, પરંતુ બધાને બતાવવા માટે એક જ Product Card component ફરીથી વાપરવામાં આવે છે.",
                    "important_points": ["Code ફરીથી લખવો પડતો નથી.", "ભૂલો શોધવી અને સુધારવી સરળ બને છે.", "Project વ્યવસ્થિત રહે છે."],
                },
                "code": "function ProductCard({ name }) {\n  return <div className='card'>{name}</div>;\n}",
                "mcq": [
                    {"key": "A", "text": "To split UI into independent, reusable building blocks", "is_correct": True},
                    {"key": "B", "text": "To replace the database entirely", "is_correct": False},
                    {"key": "C", "text": "To disable JavaScript in browsers", "is_correct": False},
                    {"key": "D", "text": "To slow down page rendering", "is_correct": False},
                ],
            },
            {
                "role": "Python Developer",
                "tech": "Python",
                "topic": "Python Basics",
                "diff": "EASY",
                "title": "What is Python?",
                "interview_en": "Python is a high-level, easy-to-read programming language widely used for web development, automation, data science, and AI.",
                "en": {
                    "question_explanation": "Explain what Python is in simple words.",
                    "simple_answer": "Python is a beginner-friendly programming language known for clean, English-like syntax. It is used to build websites, automate tasks, and power AI applications.",
                    "real_life_example": "Companies use Python to build backends with Django, analyze spreadsheets, and run AI models.",
                    "important_points": ["Simple and readable syntax.", "Huge library ecosystem.", "Used in Backend, Data Science, and AI."],
                },
                "hi": {
                    "question_explanation": "Python kya hai aur itni popular kyon hai?",
                    "simple_answer": "Python ek easy-to-read programming language hai jiska syntax simple English jaisa hota hai. Iska use Backend, Web Development, Data Science aur AI mein hota hai.",
                    "real_life_example": "Jaise Django mein website ka Backend banana ya daily office tasks ko automate karna.",
                    "important_points": ["Syntax bahut simple hai.", "Web, AI aur automation sab mein use hoti hai.", "Beginners ke liye best language hai."],
                },
                "gu": {
                    "question_explanation": "Python શું છે અને તે આટલી લોકપ્રિય શા માટે છે?",
                    "simple_answer": "Python એ સરળ અને વાંચવામાં સહેલી programming language છે. તેનો ઉપયોગ Backend, Web Development, Data Science અને AI બનાવવા માટે થાય છે.",
                    "real_life_example": "Django વડે website નું Backend બનાવવું અથવા રોજિંદા કામને automate કરવું.",
                    "important_points": ["તેનો syntax સરળ English જેવો છે.", "Web, AI અને Data Science માં વપરાય છે.", "Beginners માટે શીખવી ખૂબ સહેલી છે."],
                },
                "code": "def greet(name):\n    return f'Hello, {name}!'",
                "mcq": [
                    {"key": "A", "text": "A readable high-level programming language used for web, data, and AI", "is_correct": True},
                    {"key": "B", "text": "Only a CSS styling tool", "is_correct": False},
                    {"key": "C", "text": "A hardware router", "is_correct": False},
                    {"key": "D", "text": "A browser plugin only", "is_correct": False},
                ],
            },
            {
                "role": "Python Developer",
                "tech": "Python",
                "topic": "Error Handling",
                "diff": "EASY",
                "title": "How do you handle errors in Python?",
                "interview_en": "In Python, we handle runtime errors safely using try, except, else, and finally blocks so the application does not crash unexpectedly.",
                "en": {
                    "question_explanation": "How do you stop a Python program from crashing when something goes wrong?",
                    "simple_answer": "We wrap risky code inside a 'try' block and catch errors inside an 'except' block so the program can show a friendly message instead of crashing.",
                    "real_life_example": "If a user types letters instead of a number in a form, 'except ValueError' catches it and asks them to enter a valid number.",
                    "important_points": ["Use try and except for risky code.", "Catch specific exceptions like ValueError.", "Use finally for cleanup."],
                },
                "hi": {
                    "question_explanation": "Python mein errors ko kaise handle karte hain taaki program crash na ho?",
                    "simple_answer": "Python mein hum try aur except blocks ka use karte hain. Risky code ko try mein rakhte hain aur agar koi error aaye to except block use sambhal kar friendly message dikha deta hai.",
                    "real_life_example": "Agar user age field mein number ki jagah text daal de, to except block crash hone se bachakar sahi message dikha deta hai.",
                    "important_points": ["try block mein risky code likhein.", "except block mein error handle karein.", "finally block hamesha chalta hai."],
                },
                "gu": {
                    "question_explanation": "Python માં errors ને કેવી રીતે handle કરી શકાય જેથી program crash ન થાય?",
                    "simple_answer": "Python માં આપણે try અને except blocks નો ઉપયોગ કરીએ છીએ. જો try block માં કોઈ error આવે તો except block તેને પકડીને સરળ message બતાવે છે અને program અટકતો નથી.",
                    "real_life_example": "જો user નંબર ની જગ્યાએ અક્ષરો લખે, તો except block program ને crash થતો અટકાવીને સાચી સૂચના આપે છે.",
                    "important_points": ["try માં જોખમી code લખો.", "except વડે ચોક્કસ error પકડો.", "finally હંમેશા run થાય છે."],
                },
                "code": "try:\n    age = int(input('Age: '))\nexcept ValueError:\n    print('Please enter a valid number.')",
                "mcq": [
                    {"key": "A", "text": "Using try and except blocks", "is_correct": True},
                    {"key": "B", "text": "Ignoring all inputs", "is_correct": False},
                    {"key": "C", "text": "Restarting the computer", "is_correct": False},
                    {"key": "D", "text": "Deleting the file", "is_correct": False},
                ],
            },
            {
                "role": "Backend Developer",
                "tech": "Django",
                "topic": "Django & APIs",
                "diff": "EASY",
                "title": "What is Django?",
                "interview_en": "Django is a high-level Python web framework that follows the MVT pattern and provides built-in ORM, authentication, and admin tools to build secure backends rapidly.",
                "en": {
                    "question_explanation": "Explain what Django is and why developers choose it.",
                    "simple_answer": "Django is a Python web framework that comes with ready-made tools for databases, user login, security, and an admin panel.",
                    "real_life_example": "Instead of writing login and database setup from scratch, Django gives you secure authentication and an admin dashboard out of the box.",
                    "important_points": ["Built with Python.", "Includes ORM, Auth, and Admin Panel.", "Follows strong security defaults."],
                },
                "hi": {
                    "question_explanation": "Django kya hai aur Backend banane ke liye iska use kyon hota hai?",
                    "simple_answer": "Django ek Python web framework hai jo website ka Backend fast aur secure banane ke liye ready-made tools deta hai—jaise Authentication, Database ORM aur Admin Panel.",
                    "real_life_example": "Login system aur database setup zero se likhne ke bajaye Django yeh sab built-in deta hai.",
                    "important_points": ["Python ka popular Backend framework hai.", "Built-in Admin Panel aur Authentication milta hai.", "Security features pehle se shamil hote hain."],
                },
                "gu": {
                    "question_explanation": "Django શું છે અને Backend બનાવવા માટે તેનો ઉપયોગ શા માટે થાય છે?",
                    "simple_answer": "Django એ Python web framework છે જે website નું Backend ઝડપી અને સુરક્ષિત બનાવવા માટે Authentication, Database ORM અને Admin Panel જેવા ready-made tools આપે છે.",
                    "real_life_example": "દરેક વખતે નવેસરથી login અને database system બનાવવાને બદલે Django માં આ સુવિધાઓ તૈયાર મળે છે.",
                    "important_points": ["Python નું લોકપ્રિય Backend framework છે.", "Built-in Admin Panel અને security આપે છે.", "Development ઝડપી બનાવે છે."],
                },
                "code": None,
                "mcq": [
                    {"key": "A", "text": "A Python web framework with built-in ORM, auth, and admin tools", "is_correct": True},
                    {"key": "B", "text": "A frontend CSS framework", "is_correct": False},
                    {"key": "C", "text": "A browser image editor", "is_correct": False},
                    {"key": "D", "text": "A JavaScript compiler", "is_correct": False},
                ],
            },
            {
                "role": "Backend Developer",
                "tech": "API",
                "topic": "APIs & Architecture",
                "diff": "EASY",
                "title": "What is an API?",
                "interview_en": "An API (Application Programming Interface) is a contract that lets two software applications—such as a React frontend and a Django backend—communicate and exchange data safely.",
                "en": {
                    "question_explanation": "How would you explain an API in simple terms?",
                    "simple_answer": "An API is a messenger that takes a request from one app (like a frontend), sends it to the server, and brings back the response data.",
                    "real_life_example": "Like a waiter in a restaurant: you (Frontend) give your order to the waiter (API), who brings your food from the kitchen (Backend/Database).",
                    "important_points": ["API stands for Application Programming Interface.", "Connects Frontend and Backend.", "Commonly uses JSON over HTTP."],
                },
                "hi": {
                    "question_explanation": "API kya hoti hai aur Frontend-Backend ko kaise jodti hai?",
                    "simple_answer": "API ek bridge ya messenger ki tarah kaam karti hai jo Frontend se request lekar Backend tak pahunchati hai aur database se data laakar wapas Frontend ko deti hai.",
                    "real_life_example": "Restaurant ke waiter ki tarah: aap (Frontend) waiter (API) ko order dete hain, aur woh kitchen (Backend) se khana laakar deta hai.",
                    "important_points": ["API ka matlab Application Programming Interface hai.", "Frontend aur Backend ke beech data exchange karti hai.", "REST APIs mein JSON format use hota hai."],
                },
                "gu": {
                    "question_explanation": "API શું છે અને તે Frontend અને Backend ને કેવી રીતે જોડે છે?",
                    "simple_answer": "API એ એક messenger જેવું કામ કરે છે જે Frontend માંથી request લઈને Backend સુધી પહોંચાડે છે અને database માંથી જરૂરી data પાછો લાવે છે.",
                    "real_life_example": "Restaurant ના waiter જેવું: તમે (Frontend) waiter (API) ને order આપો છો અને તે kitchen (Backend) માંથી જમવાનું લાવી આપે છે.",
                    "important_points": ["API એટલે Application Programming Interface.", "Frontend અને Backend વચ્ચે data ની આપ-લે કરે છે.", "સામાન્ય રીતે JSON format વાપરે છે."],
                },
                "code": None,
                "mcq": [
                    {"key": "A", "text": "An interface that lets applications request and exchange data safely", "is_correct": True},
                    {"key": "B", "text": "A monitor screen resolution", "is_correct": False},
                    {"key": "C", "text": "A keyboard shortcut", "is_correct": False},
                    {"key": "D", "text": "A CSS font property", "is_correct": False},
                ],
            },
            {
                "role": "Full Stack Developer",
                "tech": "Web Architecture",
                "topic": "Frontend vs Backend",
                "diff": "EASY",
                "title": "What is the difference between frontend and backend?",
                "interview_en": "The frontend is the visual client-side interface users interact with in the browser, while the backend runs on the server to handle business logic, authentication, and database operations.",
                "en": {
                    "question_explanation": "Explain how frontend and backend differ in a web application.",
                    "simple_answer": "Frontend is everything the user sees and clicks on the screen (HTML, CSS, React). Backend works behind the scenes on the server (Python, Django, Database) to store data and check permissions.",
                    "real_life_example": "In a banking app, the buttons and balance screen are the Frontend; verifying your password and updating your account balance safely happens on the Backend.",
                    "important_points": ["Frontend = User Interface (React, HTML, CSS).", "Backend = Server Logic & Security (Django, Python, APIs).", "Database stores persistent data."],
                },
                "hi": {
                    "question_explanation": "Frontend aur Backend mein kya antar hota hai?",
                    "simple_answer": "Frontend woh hissa hai jo user ko screen par dikhta hai (buttons, forms, design). Backend server par chalta hai jahan login check, business logic aur database ka kaam hota hai.",
                    "real_life_example": "Jaise ATM ki screen Frontend hai, aur andar aapka PIN verify karke balance update karna Backend ka kaam hai.",
                    "important_points": ["Frontend browser mein chalta hai (React, HTML, CSS).", "Backend server par chalta hai (Python, Django, Database).", "Dono API ke through baat karte hain."],
                },
                "gu": {
                    "question_explanation": "Frontend અને Backend વચ્ચે શું તફાવત છે?",
                    "simple_answer": "Frontend એ ભાગ છે જે user ને screen પર દેખાય છે (buttons, forms, design). Backend server પર ચાલે છે જ્યાં login verification, logic અને database નું કામ થાય છે.",
                    "real_life_example": "જેમ ATM ની screen એ Frontend છે, અને અંદર PIN check કરીને પૈસા અને balance update કરવાનું કામ Backend કરે છે.",
                    "important_points": ["Frontend browser માં ચાલે છે (React, HTML, CSS).", "Backend server પર ચાલે છે (Python, Django, Database).", "બંને API દ્વારા જોડાયેલા હોય છે."],
                },
                "code": None,
                "mcq": [
                    {"key": "A", "text": "Frontend is the user-facing interface; backend handles server logic and databases", "is_correct": True},
                    {"key": "B", "text": "Frontend stores all passwords on the user's screen", "is_correct": False},
                    {"key": "C", "text": "Backend only chooses button colors", "is_correct": False},
                    {"key": "D", "text": "They are identical names for HTML", "is_correct": False},
                ],
            },
            {
                "role": "Backend Developer",
                "tech": "SQL",
                "topic": "Databases",
                "diff": "EASY",
                "title": "What is a database?",
                "interview_en": "A database is an organized system for storing, retrieving, updating, and protecting application data reliably—such as PostgreSQL for structured relational tables.",
                "en": {
                    "question_explanation": "Explain what a database is and why every real application needs one.",
                    "simple_answer": "A database is an organized digital storage system where apps save information like user accounts, questions, and test scores safely so nothing is lost when you refresh.",
                    "real_life_example": "Like a digital filing cabinet with labeled folders (tables) for Users, Questions, and Results.",
                    "important_points": ["Stores data permanently.", "Allows fast searching and filtering.", "PostgreSQL uses SQL tables and relationships."],
                },
                "hi": {
                    "question_explanation": "Database kya hota hai aur apps ko iski zaroorat kyon hoti hai?",
                    "simple_answer": "Database ek organized digital storage hai jahan app ka saara data—jaise user profile, questions aur mock test results—safely save rehta hai.",
                    "real_life_example": "Ek digital almirah ki tarah jisme alag-alag files (tables) mein Users aur Results ka record rakha jata hai.",
                    "important_points": ["Data permanently save rehta hai.", "Search aur filter fast hota hai.", "PostgreSQL aur SQL tables data ko jodne mein help karte hain."],
                },
                "gu": {
                    "question_explanation": "Database શું છે અને દરેક app ને તેની જરૂર શા માટે પડે છે?",
                    "simple_answer": "Database એ એક વ્યવસ્થિત digital storage છે જ્યાં user ની માહિતી, questions અને test results સુરક્ષિત રીતે save રહે છે.",
                    "real_life_example": "એક digital કબાટ જેવું જેમાં અલગ-અલગ tables માં Users અને Results ની માહિતી વ્યવસ્થિત રાખવામાં આવે છે.",
                    "important_points": ["Data કાયમી ધોરણે save રહે છે.", "ઝડપથી search અને filter કરી શકાય છે.", "PostgreSQL અને SQL સંબંધિત data ને સાચવે છે."],
                },
                "code": "SELECT id, email FROM accounts_user WHERE is_active = TRUE;",
                "mcq": [
                    {"key": "A", "text": "An organized system for storing and retrieving application data safely", "is_correct": True},
                    {"key": "B", "text": "A CSS animation library", "is_correct": False},
                    {"key": "C", "text": "A temporary browser tab", "is_correct": False},
                    {"key": "D", "text": "An image file format", "is_correct": False},
                ],
            },
            {
                "role": "Frontend Developer",
                "tech": "JavaScript",
                "topic": "JavaScript Basics",
                "diff": "EASY",
                "title": "What is JavaScript?",
                "interview_en": "JavaScript is the programming language of the web that makes web pages interactive—handling button clicks, form validation, API requests, and dynamic updates.",
                "en": {
                    "question_explanation": "What role does JavaScript play in building websites?",
                    "simple_answer": "JavaScript adds interactivity to web pages. While HTML gives structure and CSS adds design, JavaScript handles actions like clicking buttons, checking forms, and loading data from APIs.",
                    "real_life_example": "When you click 'Submit' on a form and instantly see an error or confirmation without reloading the page, JavaScript is doing that work.",
                    "important_points": ["Runs in every web browser.", "Powers React and modern web apps.", "Makes pages dynamic and interactive."],
                },
                "hi": {
                    "question_explanation": "JavaScript kya hai aur website mein iska kya role hai?",
                    "simple_answer": "JavaScript website ko interactive banati hai. HTML structure deta hai, CSS design deta hai, aur JavaScript button click, form check aur API call jaise actions sambhalti hai.",
                    "real_life_example": "Jab aap form par Submit dabate hain aur page reload hue bina turant message dikhta hai, woh JavaScript ki wajah se hota hai.",
                    "important_points": ["Har browser mein chalti hai.", "React bhi JavaScript par bani hai.", "Website ko dynamic banati hai."],
                },
                "gu": {
                    "question_explanation": "JavaScript શું છે અને website બનાવવામાં તેની શું ભૂમિકા છે?",
                    "simple_answer": "JavaScript website ને interactive બનાવે છે. HTML માળખું આપે છે, CSS design આપે છે, અને JavaScript button click, form check અને API call જેવી ક્રિયાઓ સંભાળે છે.",
                    "real_life_example": "જ્યારે તમે form માં Submit દબાવો અને page reload થયા વગર તરત જવાબ દેખાય, તે JavaScript ના કારણે થાય છે.",
                    "important_points": ["દરેક browser માં ચાલે છે.", "React પણ JavaScript પર આધારિત છે.", "Website ને dynamic બનાવે છે."],
                },
                "code": None,
                "mcq": [
                    {"key": "A", "text": "The programming language that makes web pages interactive and dynamic", "is_correct": True},
                    {"key": "B", "text": "A relational database engine", "is_correct": False},
                    {"key": "C", "text": "A hardware cable standard", "is_correct": False},
                    {"key": "D", "text": "A PDF viewer", "is_correct": False},
                ],
            },
        ]

        for item in beginner_multilingual:
            role = JobRole.objects.filter(name=item["role"]).first()
            if not role:
                continue
            q_hash = Question.compute_hash(item["title"], role.id)
            q, _ = Question.objects.update_or_create(
                normalized_hash=q_hash,
                defaults={
                    "industry": role.career_field.industry,
                    "career_field": role.career_field,
                    "job_role": role,
                    "experience_level": fresher,
                    "category": tech_cat,
                    "language": en,
                    "difficulty": item["diff"],
                    "title": item["title"],
                    "technology": item["tech"],
                    "topic": item["topic"],
                    "question_type": "HYBRID",
                    "mcq_options_json": item["mcq"],
                    "related_skills_json": [item["tech"], item["topic"]],
                    "source_type": "ADMIN_CURATED",
                    "review_status": "APPROVED",
                },
            )
            loc = {
                "en": item["en"],
                "hi": item["hi"],
                "hinglish": item["hi"],
                "gu": item["gu"],
            }
            QuestionAnswer.objects.update_or_create(
                question=q,
                defaults={
                    "question_explanation": item["en"]["question_explanation"],
                    "simple_answer": item["en"]["simple_answer"],
                    "interview_answer_en": item["interview_en"],
                    "detailed_answer": item["interview_en"],
                    "simple_explanation": item["en"]["simple_answer"],
                    "technical_explanation": item["interview_en"],
                    "real_world_example": item["en"]["real_life_example"],
                    "practical_example": item["en"]["real_life_example"],
                    "code_example": item["code"],
                    "common_mistakes": "Using complex jargon without explaining the basic purpose clearly.",
                    "interview_tips": "Give a 1-line definition first, then share one short real-life example.",
                    "important_points": item["en"]["important_points"],
                    "related_topics": [item["tech"], item["topic"], item["role"]],
                    "localized_content_json": loc,
                },
            )

        # Keep multi-industry starter questions updated with interview_answer_en & localized_content
        starter_items = [
            (
                "Software Development",
                "Backend Developer",
                tech_cat,
                "MEDIUM",
                "How do you prevent N+1 query problems in Django REST Framework serializers?",
                "Use select_related for ForeignKey/OneToOne relationships and prefetch_related for ManyToMany/reverse relations in the queryset before passing data to serializers.",
                "Instead of firing one database query per row inside a loop, fetch related records upfront in 1-2 queries.",
                "Annotate queryset counts with Count() and avoid running SerializerMethodField DB queries per object.",
                "An API listing 50 orders with customer names drops from 51 SQL queries to 1 SQL JOIN using select_related('customer').",
                "def get_queryset(self):\n    return Order.objects.select_related('customer').prefetch_related('items')",
                [{"key": "A", "text": "Use select_related and prefetch_related on the queryset", "is_correct": True}, {"key": "B", "text": "Move queries inside SerializerMethodField", "is_correct": False}, {"key": "C", "text": "Disable database indexes", "is_correct": False}, {"key": "D", "text": "Fetch all tables into global variables", "is_correct": False}],
            ),
            (
                "Digital Marketing",
                "SEO Specialist",
                scen_cat,
                "MEDIUM",
                "Organic traffic dropped 35% after a site redesign. How do you diagnose and recover rankings?",
                "Audit 301 redirect mappings, robots.txt/noindex tags, canonical tags, Core Web Vitals, and Search Console crawl errors immediately.",
                "Check whether search engines lost access to old URLs or failed to follow updated page structures.",
                "Compare pre- and post-launch URL inventories, verify XML sitemaps, and inspect server log status codes.",
                "An e-commerce site forgot 301 redirects on category URLs; restoring redirect rules recovered 90% of organic traffic within 3 weeks.",
                None,
                [{"key": "A", "text": "Audit 301 redirects, indexability tags, and Search Console crawl stats", "is_correct": True}, {"key": "B", "text": "Delete the XML sitemap", "is_correct": False}, {"key": "C", "text": "Block crawlers via robots.txt", "is_correct": False}, {"key": "D", "text": "Duplicate all landing pages", "is_correct": False}],
            ),
            (
                "Finance and Accounting",
                "Financial Analyst",
                tech_cat,
                "MEDIUM",
                "Explain how a $10 increase in depreciation flows through the three financial statements.",
                "Assuming a 25% tax rate: Income Statement net income drops by $7.50; Cash Flow Statement adds back $10 depreciation so cash rises by $2.50; Balance Sheet cash rises $2.50, PP&E drops $10, and retained earnings drop $7.50.",
                "Depreciation is a non-cash expense that lowers taxable profit and saves tax cash.",
                "Track EBIT impact (-$10), tax shield (+$2.50), Net Income (-$7.50), CFO (+$2.50), and Assets = Liabilities + Equity balance.",
                "Capital-intensive logistics firms use depreciation tax shields to improve operating cash flow projections.",
                None,
                [{"key": "A", "text": "Net income decreases while non-cash add-back creates a tax-shield cash inflow", "is_correct": True}, {"key": "B", "text": "Cash decreases by the full $10 immediately", "is_correct": False}, {"key": "C", "text": "Balance sheet assets increase by $10", "is_correct": False}, {"key": "D", "text": "Retained earnings are unaffected", "is_correct": False}],
            ),
            (
                "Healthcare",
                "Healthcare Administrator",
                scen_cat,
                "MEDIUM",
                "How do you reduce outpatient clinic wait times without compromising patient safety or compliance?",
                "Analyze arrival-to-provider bottlenecks, implement pre-visit digital intake, stagger appointment templates by visit complexity, and enforce strict HIPAA access controls.",
                "Separate routine follow-ups from complex consults and collect paperwork before the patient arrives.",
                "Track cycle time KPIs (check-in, rooming, provider time) and run Plan-Do-Study-Act (PDSA) iterations.",
                "Introducing pre-visit intake reduced lobby wait times by 28% across a 12-provider clinic.",
                None,
                [{"key": "A", "text": "Optimize scheduling templates, digital intake, and cycle-time bottleneck tracking", "is_correct": True}, {"key": "B", "text": "Skip identity verification during check-in", "is_correct": False}, {"key": "C", "text": "Double-book every slot blindly", "is_correct": False}, {"key": "D", "text": "Remove clinical documentation steps", "is_correct": False}],
            ),
        ]

        for ind_name, role_name, cat, diff, title, ans, simple, tech_exp, real_ex, code_ex, mcq_opts in starter_items:
            role = JobRole.objects.filter(name=role_name).first()
            if not role:
                continue
            q_hash = Question.compute_hash(title, role.id)
            q, _ = Question.objects.update_or_create(
                normalized_hash=q_hash,
                defaults={
                    "industry": role.career_field.industry,
                    "career_field": role.career_field,
                    "job_role": role,
                    "experience_level": inter,
                    "category": cat,
                    "language": en,
                    "difficulty": diff,
                    "title": title,
                    "topic": cat.name,
                    "question_type": "HYBRID",
                    "mcq_options_json": mcq_opts,
                    "related_skills_json": role.typical_skills,
                    "source_type": "ADMIN_CURATED",
                    "review_status": "APPROVED",
                },
            )
            QuestionAnswer.objects.update_or_create(
                question=q,
                defaults={
                    "question_explanation": simple,
                    "simple_answer": simple,
                    "interview_answer_en": ans,
                    "detailed_answer": ans,
                    "simple_explanation": simple,
                    "technical_explanation": tech_exp,
                    "real_world_example": real_ex,
                    "practical_example": real_ex,
                    "code_example": code_ex,
                    "common_mistakes": "Giving vague textbook definitions without connecting to real-world impact.",
                    "interview_tips": "Walk through your answer step by step with concrete numbers or examples.",
                    "related_topics": role.typical_skills,
                },
            )

        if options.get("with_demo_accounts"):
            sa_role = UserRole.objects.get(code=UserRole.SUPER_ADMIN)
            norm_role = UserRole.objects.get(code=UserRole.NORMAL_USER)
            if not User.objects.filter(email="superadmin@xipra.local").exists():
                sa = User.objects.create_superuser("superadmin@xipra.local", "Platform Super Admin", "SuperAdmin123!", role=sa_role)
                UserProfile.objects.create(user=sa, preferred_language=en)
            if not User.objects.filter(email="candidate@xipra.local").exists():
                cand = User.objects.create_user(
                    "candidate@xipra.local",
                    "Demo Candidate",
                    "Candidate123!",
                    role=norm_role,
                    account_status=User.STATUS_ACTIVE,
                    is_email_verified=True,
                )
                UserProfile.objects.create(user=cand, preferred_language=en)
                UserSubscription.objects.create(user=cand, plan=free_plan, status="ACTIVE", starts_at=cand.created_at)

        self.stdout.write(self.style.SUCCESS("Platform taxonomy, plans, and starter content seeded successfully."))
