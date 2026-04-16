import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import AlumniProfile, StudentProfile, User
from alumni_connect.models import ChatConversation, ChatMessage, Donation, JobApplication, JobPosting, MentorshipFeedback, VerificationToken
from events.models import Event
from queries.models import Answer, Query


def avatar_url(name):
    return f"https://api.dicebear.com/7.x/initials/png?seed={name.replace(' ', '%20')}"


STUDENT_ROWS = [
    ("Aarav Mehta", "S24C001", "aarav.student@demo.edu", "StuDemo001!", 2027, "B.Tech", "Computer Science and Engineering", "Full Stack Development", "Smart irrigation dashboard for agriculture", "8.91", "89.40", "Jaipur", ["React", "Node.js", "MongoDB", "REST APIs"]),
    ("Ishaan Kapoor", "S24C002", "ishaan.student@demo.edu", "StuDemo002!", 2027, "B.Tech", "Computer Science and Engineering", "Cyber Security", "Secure farm sensor network", "8.55", "91.20", "Delhi", ["Network Security", "Wireshark", "Kali Linux", "OWASP"]),
    ("Vihaan Sharma", "S24C003", "vihaan.student@demo.edu", "StuDemo003!", 2026, "B.Tech", "Computer Science and Engineering", "Cloud Computing", "Scalable agri data processing pipeline", "9.02", "87.75", "Noida", ["AWS", "Docker", "Kubernetes", "Terraform"]),
    ("Aditya Rao", "S24C004", "aditya.student@demo.edu", "StuDemo004!", 2026, "B.Tech", "Computer Science and Engineering", "Artificial Intelligence", "Crop disease prediction model", "9.10", "90.00", "Hyderabad", ["Python", "TensorFlow", "OpenCV", "ML"]),
    ("Kunal Verma", "S24C005", "kunal.student@demo.edu", "StuDemo005!", 2027, "B.Tech", "Computer Science and Engineering", "Data Science", "Yield prediction analytics platform", "8.63", "86.90", "Pune", ["Pandas", "NumPy", "Power BI", "SQL"]),
    ("Rohan Basu", "S24C006", "rohan.basu.student@demo.edu", "StuDemo006!", 2027, "B.Tech", "Computer Science and Engineering", "DevOps", "CI/CD for agri-tech deployment", "8.44", "88.10", "Kolkata", ["Jenkins", "GitHub Actions", "Docker", "Linux"]),
    ("Mehul Sinha", "S24C007", "mehul.student@demo.edu", "StuDemo007!", 2026, "B.Tech", "Computer Science and Engineering", "Mobile App Development", "Farmer advisory Android app", "8.70", "92.15", "Patna", ["React Native", "Expo", "Firebase", "UI Design"]),
    ("Harshit Jain", "S24C008", "harshit.student@demo.edu", "StuDemo008!", 2027, "B.Tech", "Computer Science and Engineering", "Blockchain", "Crop supply-chain traceability ledger", "8.29", "84.85", "Indore", ["Solidity", "Web3", "Smart Contracts", "JavaScript"]),
    ("Rahul Nair", "S24C009", "rahul.student@demo.edu", "StuDemo009!", 2026, "B.Tech", "Computer Science and Engineering", "UI UX Engineering", "Accessible agri marketplace interface", "8.76", "93.20", "Kochi", ["Figma", "Design Systems", "React", "Accessibility"]),
    ("Nitin Yadav", "S24C010", "nitin.student@demo.edu", "StuDemo010!", 2027, "B.Tech", "Computer Science and Engineering", "Software Testing and QA", "Automated testing suite for agri platform", "8.38", "88.60", "Lucknow", ["Selenium", "Postman", "JUnit", "Test Automation"]),
]


ALUMNI_ROWS = [
    ("Vikram Sethi", "A19C001", "vikram.alumni@demo.edu", "AluDemo001!", 2019, "AgriStack Labs", "Senior Full Stack Engineer", "React, Django, AWS microservices", "Full stack product architecture", 7, "Computer Science and Engineering", "Full Stack Development", ["React", "Django", "System Design", "Agri SaaS"], "Bengaluru", True),
    ("Aman Khurana", "A19C002", "aman.alumni@demo.edu", "AluDemo002!", 2018, "SecureLeaf Tech", "Cyber Security Analyst", "SOC monitoring, SIEM, threat intelligence", "Network defense and app security", 6, "Computer Science and Engineering", "Cyber Security", ["Cyber Security", "OWASP", "SOC", "Penetration Testing"], "Pune", True),
    ("Neeraj Malhotra", "A19C003", "neeraj.alumni@demo.edu", "AluDemo003!", 2017, "CloudHarvest", "Cloud Solutions Architect", "AWS, Kubernetes, serverless pipelines", "Cloud migration and platform engineering", 8, "Computer Science and Engineering", "Cloud Computing", ["AWS", "Kubernetes", "Docker", "Cloud Architecture"], "Hyderabad", True),
    ("Sonal Gupta", "A19C004", "sonal.alumni@demo.edu", "AluDemo004!", 2020, "CropVision", "ML Engineer", "PyTorch, MLOps, computer vision", "AI systems for crop diagnostics", 5, "Computer Science and Engineering", "Artificial Intelligence", ["AI", "Machine Learning", "PyTorch", "Computer Vision"], "Mumbai", True),
    ("Ritika Bedi", "A19C005", "ritika.bedi.alumni@demo.edu", "AluDemo005!", 2018, "FarmIQ Analytics", "Data Scientist", "Python analytics stack and forecasting models", "Data science and predictive modeling", 6, "Computer Science and Engineering", "Data Science", ["Python", "Data Science", "Forecasting", "Power BI"], "Gurugram", True),
    ("Raghav Menon", "A19C006", "raghav.alumni@demo.edu", "AluDemo006!", 2017, "DeployGrid", "DevOps Lead", "CI/CD, observability, container platforms", "DevOps and infra automation", 8, "Computer Science and Engineering", "DevOps", ["DevOps", "CI/CD", "Linux", "Monitoring"], "Chennai", True),
    ("Manav Bhat", "A19C007", "manav.alumni@demo.edu", "AluDemo007!", 2020, "AgroApp Works", "Mobile App Engineer", "React Native and offline sync systems", "Cross-platform mobile apps", 5, "Computer Science and Engineering", "Mobile App Development", ["React Native", "Expo", "App UX", "Offline First"], "Kochi", True),
    ("Tanya Arora", "A19C008", "tanya.alumni@demo.edu", "AluDemo008!", 2019, "TraceChain Logistics", "Blockchain Developer", "Smart contracts and Web3 supply systems", "Blockchain-based traceability platforms", 6, "Computer Science and Engineering", "Blockchain", ["Blockchain", "Solidity", "Web3", "Supply Chain"], "Noida", True),
    ("Arpit Saxena", "A19C009", "arpit.alumni@demo.edu", "AluDemo009!", 2018, "Interface Bloom", "Frontend Architect", "React design systems and accessibility", "UI engineering and experience design", 7, "Computer Science and Engineering", "UI UX Engineering", ["Figma", "Frontend", "Accessibility", "Design Systems"], "Jaipur", True),
    ("Pooja Tandon", "A19C010", "pooja.alumni@demo.edu", "AluDemo010!", 2020, "QualityNest", "QA Automation Engineer", "Automation frameworks and API validation", "Testing strategy and QA automation", 5, "Computer Science and Engineering", "Software Testing and QA", ["Testing", "Selenium", "Postman", "QA"], "Lucknow", True),
]

STUDENT_ROWS += [
    ("Diya Sharma", "S24I011", "diya.student@demo.edu", "StuDemo011!", 2027, "B.Tech", "Information Technology", "Data Analytics", "Crop price forecasting", "8.88", "90.10", "Pune", ["Python", "Pandas", "Power BI", "Excel"]),
    ("Kabir Joshi", "S24E012", "kabir.student@demo.edu", "StuDemo012!", 2026, "B.Tech", "Electronics and Communication Engineering", "IoT Systems", "Soil health sensor kit", "8.41", "87.30", "Ahmedabad", ["Embedded C", "Sensors", "MQTT", "ESP32"]),
    ("Ananya Verma", "S24M013", "ananya.student@demo.edu", "StuDemo013!", 2027, "B.Tech", "Mechanical Engineering", "Product Design", "Agri-drone attachment", "8.67", "91.00", "Bhopal", ["CAD", "SolidWorks", "Prototyping", "Design Thinking"]),
    ("Rohan Patel", "S24V014", "rohan.student@demo.edu", "StuDemo014!", 2026, "B.Tech", "Civil Engineering", "GIS Mapping", "Water canal optimization", "8.12", "85.75", "Surat", ["QGIS", "AutoCAD", "Surveying", "Mapping"]),
    ("Sneha Iyer", "S24B015", "sneha.student@demo.edu", "StuDemo015!", 2027, "B.Tech", "Biotechnology", "Agri Biotech", "Organic fertilizer starter", "9.03", "92.80", "Chennai", ["Genetics", "Lab Research", "Documentation", "Bioprocess"]),
    ("Yash Kulkarni", "S24L016", "yash.student@demo.edu", "StuDemo016!", 2026, "B.Tech", "Electrical Engineering", "Renewable Energy", "Solar pump monitoring", "8.54", "88.40", "Nagpur", ["MATLAB", "Solar", "Circuit Design", "Power Systems"]),
    ("Tanishq Rao", "S24A017", "tanishq.student@demo.edu", "StuDemo017!", 2027, "B.Tech", "Agricultural Engineering", "Precision Farming", "Automated seeding robot", "8.47", "86.50", "Indore", ["Robotics", "CAD", "Automation", "Field Testing"]),
    ("Ishita Das", "S24F018", "ishita.student@demo.edu", "StuDemo018!", 2026, "B.Tech", "Food Technology", "Supply Chain Tech", "Farm-to-market cold chain", "8.73", "89.60", "Kolkata", ["Quality Control", "Logistics", "Excel", "Food Safety"]),
    ("Prerna Bhatia", "S24H019", "prerna.student@demo.edu", "StuDemo019!", 2027, "B.Tech", "Chemical Engineering", "Process Optimization", "Bio-fertilizer process monitoring", "8.35", "84.95", "Vadodara", ["Process Design", "Simulation", "ChemCAD", "Analysis"]),
    ("Sarthak Tiwari", "S24R020", "sarthak.student@demo.edu", "StuDemo020!", 2026, "B.Tech", "Robotics and Automation", "Autonomous Systems", "Autonomous weed removal rover", "8.93", "90.55", "Kanpur", ["ROS", "Computer Vision", "Automation", "Sensors"]),
]

ALUMNI_ROWS += [
    ("Priya Nair", "A19I011", "priya.alumni@demo.edu", "AluDemo011!", 2019, "FreshFields AI", "Data Scientist", "Forecasting models and analytics pipelines", "Applied data analytics", 6, "Information Technology", "Data Analytics", ["Analytics", "Python", "BI", "Forecasting"], "Hyderabad", True),
    ("Arjun Kapoor", "A19E012", "arjun.alumni@demo.edu", "AluDemo012!", 2018, "FarmSense", "IoT Architect", "Sensor networks and telemetry systems", "IoT architecture for smart farming", 8, "Electronics and Communication Engineering", "IoT Systems", ["IoT", "ESP32", "MQTT", "Sensors"], "Noida", True),
    ("Nidhi Bansal", "A19M013", "nidhi.alumni@demo.edu", "AluDemo013!", 2016, "AgriMotion", "Mechanical Design Lead", "CAD-driven machinery design", "Mechanical product design", 9, "Mechanical Engineering", "Product Design", ["CAD", "Prototyping", "Mechanical Design", "Simulation"], "Pune", True),
    ("Karan Malhotra", "A19V014", "karan.alumni@demo.edu", "AluDemo014!", 2020, "GeoCrop Solutions", "GIS Consultant", "Spatial mapping for irrigation planning", "GIS and drone-based mapping", 5, "Civil Engineering", "GIS Mapping", ["GIS", "QGIS", "Surveying", "Water Mapping"], "Gurugram", True),
    ("Ritika Sen", "A19B015", "ritika.alumni@demo.edu", "AluDemo015!", 2021, "BioHarvest", "Research Associate", "Bio-input trials and lab validation", "Agricultural biotechnology", 4, "Biotechnology", "Agri Biotech", ["Biotech", "Lab Research", "Trials", "Documentation"], "Kolkata", True),
    ("Aditya Menon", "A19L016", "aditya.alumni@demo.edu", "AluDemo016!", 2019, "SunGrid Rural", "Energy Systems Engineer", "Solar irrigation infrastructure", "Renewable energy systems", 6, "Electrical Engineering", "Renewable Energy", ["Solar", "Electrical Design", "SCADA", "Power Systems"], "Kochi", True),
    ("Harsh Vardhan", "A19A017", "harsh.alumni@demo.edu", "AluDemo017!", 2018, "AgriBotix", "Automation Specialist", "Autonomous farm robotics", "Precision farming automation", 7, "Agricultural Engineering", "Precision Farming", ["Automation", "Robotics", "PLC", "Precision Farming"], "Bhopal", True),
    ("Neha Arora", "A19F018", "neha.alumni@demo.edu", "AluDemo018!", 2017, "ColdChain Circle", "Operations Manager", "Farm logistics and warehouse operations", "Supply-chain systems", 8, "Food Technology", "Supply Chain Tech", ["Supply Chain", "Cold Chain", "ERP", "Operations"], "Delhi", True),
    ("Bhavya Chawla", "A19H019", "bhavya.alumni@demo.edu", "AluDemo019!", 2019, "ChemAg Process", "Process Engineer", "Fertilizer process optimization lines", "Chemical process efficiency", 6, "Chemical Engineering", "Process Optimization", ["Process Design", "Simulation", "Optimization", "Quality"], "Vadodara", True),
    ("Suresh Pillai", "A19R020", "suresh.alumni@demo.edu", "AluDemo020!", 2018, "RoboField Systems", "Robotics Engineer", "Autonomous navigation and field robotics", "Robotics and embedded automation", 7, "Robotics and Automation", "Autonomous Systems", ["ROS", "Robotics", "Sensors", "Control Systems"], "Chandigarh", True),
]


class Command(BaseCommand):
    help = "Seed 20 student and 20 alumni demo profiles and export credential details."

    def handle(self, *args, **options):
        credentials_path = Path(__file__).resolve().parents[4] / "demo_profile_credentials.json"
        admin, _ = User.objects.get_or_create(
            email="admin@alumniconnect.demo",
            defaults={"role": User.ADMIN, "first_name": "Campus", "last_name": "Admin", "custom_id": "ADM0001", "is_staff": True, "is_superuser": True, "is_active": True},
        )
        admin.set_password("Admin@123")
        admin.custom_id = "ADM0001"
        admin.role = User.ADMIN
        admin.is_staff = True
        admin.is_superuser = True
        admin.is_active = True
        admin.save()

        student_users = []
        alumni_users = []

        for row in STUDENT_ROWS:
            name, registration_no, email, password, passing_year, department, branch, domain, project_interest, cgpa, attendance, location, skills = row
            first_name, last_name = name.split(" ", 1)
            user, _ = User.objects.get_or_create(email=email, defaults={"role": User.STUDENT, "first_name": first_name, "last_name": last_name, "custom_id": registration_no})
            user.first_name = first_name
            user.last_name = last_name
            user.role = User.STUDENT
            user.custom_id = registration_no
            user.set_password(password)
            user.save()
            StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "department": department,
                    "branch": branch,
                    "graduation_year": passing_year,
                    "bio": f"{name} is currently exploring {project_interest.lower()}.",
                    "domain_interest": domain,
                    "project_interest": project_interest,
                    "location": location,
                    "skills": skills,
                    "current_cgpa": cgpa,
                    "current_attendance": attendance,
                    "profile_picture_url": avatar_url(name),
                    "linkedin_url": f"https://linkedin.com/in/{first_name.lower()}-{last_name.lower()}",
                    "profile_import_source": "Structured Demo Seed",
                },
            )
            student_users.append(user)

        for row in ALUMNI_ROWS:
            name, registration_no, email, password, passing_year, company, designation, tech_working_on, expertise_in, experience, branch, college_niche, help_topics, location, verified = row
            first_name, last_name = name.split(" ", 1)
            user, _ = User.objects.get_or_create(email=email, defaults={"role": User.ALUMNI, "first_name": first_name, "last_name": last_name, "custom_id": registration_no})
            user.first_name = first_name
            user.last_name = last_name
            user.role = User.ALUMNI
            user.custom_id = registration_no
            user.set_password(password)
            user.save()
            AlumniProfile.objects.update_or_create(
                user=user,
                defaults={
                    "passing_year": passing_year,
                    "company": company,
                    "designation": designation,
                    "experience": experience,
                    "verified": verified,
                    "branch": branch,
                    "domain_expertise": expertise_in,
                    "project_focus": tech_working_on,
                    "location": location,
                    "skills": help_topics,
                    "help_topics": help_topics,
                    "profile_picture_url": avatar_url(name),
                    "linkedin_url": f"https://linkedin.com/in/{first_name.lower()}-{last_name.lower()}",
                    "profile_import_source": "Structured Demo Seed",
                },
            )
            alumni_users.append(user)
            VerificationToken.objects.update_or_create(user=user, defaults={"metadata": {"seeded": True, "company": company}})

        for student, alumni in zip(student_users, alumni_users):
            query, _ = Query.objects.get_or_create(
                student=student,
                title=f"{student.first_name}'s mentorship request",
                defaults={
                    "description": f"Need guidance for {student.student_profile.project_interest.lower()} with support in {student.student_profile.domain_interest.lower()}.",
                    "status": Query.COMPLETED,
                    "accepted_by": alumni,
                },
            )
            query.status = Query.COMPLETED
            query.accepted_by = alumni
            query.save()
            Answer.objects.get_or_create(query=query, alumni=alumni, defaults={"content": f"I can guide you on {alumni.alumni_profile.help_topics[0].lower()} and related implementation choices."})
            MentorshipFeedback.objects.get_or_create(student=student, alumni=alumni, query=query, defaults={"rating": 5, "feedback": "Helpful domain-specific mentoring support."})
            conversation, _ = ChatConversation.objects.get_or_create(student=student, alumni=alumni, query=query, defaults={"topic": student.student_profile.project_interest})
            if not conversation.messages.exists():
                ChatMessage.objects.create(conversation=conversation, sender=student, message=f"I need help with {student.student_profile.project_interest.lower()}.")
                ChatMessage.objects.create(conversation=conversation, sender=alumni, message=f"I can help with {', '.join(alumni.alumni_profile.help_topics[:2])}.")

        for index, alumni in enumerate(alumni_users):
            job, _ = JobPosting.objects.get_or_create(
                alumni=alumni,
                title=f"{alumni.alumni_profile.designation} Opportunity",
                defaults={
                    "company": alumni.alumni_profile.company,
                    "location": alumni.alumni_profile.location,
                    "skills": alumni.alumni_profile.help_topics,
                    "branch_preference": alumni.alumni_profile.branch,
                    "employment_type": JobPosting.INTERN if index % 2 == 0 else JobPosting.FULL_TIME,
                    "description": f"Opportunity for students interested in {alumni.alumni_profile.domain_expertise.lower()}.",
                    "application_link": "https://example.com/apply",
                },
            )
            JobApplication.objects.get_or_create(job=job, student=student_users[index], defaults={"statement": "Interested in learning directly from alumni-led teams."})

        for index, alumni in enumerate(alumni_users[:12]):
            Donation.objects.get_or_create(alumni=alumni, purpose="Student innovation and mentorship support", defaults={"amount": 10000 + (index * 1000), "note": "Demo alumni contribution record."})

        event, _ = Event.objects.get_or_create(
            title="Cross-Stream Alumni Mentorship Summit",
            defaults={
                "description": "Students connect with alumni across engineering streams and niches.",
                "date": timezone.now() + timezone.timedelta(days=10),
                "created_by": admin,
            },
        )
        for alumni in alumni_users[:15]:
            event.register_user(alumni)

        export_payload = {
            "generated_at": timezone.now().isoformat(),
            "common_notes": {"student_count": len(STUDENT_ROWS), "alumni_count": len(ALUMNI_ROWS), "cse_students": 10, "cse_alumni": 10},
            "students": [
                {
                    "name": name,
                    "registration_no": registration_no,
                    "password": password,
                    "passing_year": passing_year,
                    "profile_picture": avatar_url(name),
                    "branch": branch,
                    "domain": domain,
                    "current_cgpa": cgpa,
                    "current_attendance": attendance,
                    "email": email,
                    "skills": skills,
                    "project_interest": project_interest,
                }
                for name, registration_no, email, password, passing_year, department, branch, domain, project_interest, cgpa, attendance, location, skills in STUDENT_ROWS
            ],
            "alumni": [
                {
                    "name": name,
                    "registration_no": registration_no,
                    "password": password,
                    "passing_year": passing_year,
                    "profile_picture": avatar_url(name),
                    "current_company": company,
                    "tech_working_on": tech_working_on,
                    "expertise_in": expertise_in,
                    "experience_years": experience,
                    "college_stream": branch,
                    "college_niche": college_niche,
                    "can_help_with": help_topics,
                    "email": email,
                }
                for name, registration_no, email, password, passing_year, company, designation, tech_working_on, expertise_in, experience, branch, college_niche, help_topics, location, verified in ALUMNI_ROWS
            ],
        }
        credentials_path.write_text(json.dumps(export_payload, indent=2), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Seeded 20 students and 20 alumni. Credentials exported to {credentials_path}"))
