"""
Script tạo kho đề thi Listening chuẩn Cambridge IELTS:
Bao gồm 4 Recordings x 10 câu hỏi = 40 câu hỏi hoàn chỉnh.
Cấu trúc chuẩn khớp với giao diện IELTS Listening:
- Recording 1 (10 câu hỏi): #[Listening] Note/Form Completion, #[Listening] Table Completion
- Recording 2 (10 câu hỏi): #[Listening] Matching
- Recording 3 (10 câu hỏi): #[Listening] Matching, #[Listening] Map/Plan/Diagram Labelling
- Recording 4 (10 câu hỏi): #[Listening] Note/Form Completion
"""

import json
from pathlib import Path


def generate_listening_bank():
    exam_01 = {
        "id": "listening_ielts_01",
        "title": "Cambridge IELTS 18 - Practice Listening Test 1",
        "category": "IELTS Academic / General Training",
        "time_limit_minutes": 30,
        "sections": [
            # =================================================================
            # RECORDING 1: 10 câu hỏi
            # Tags: #[Listening] Note/Form Completion, #[Listening] Table Completion
            # =================================================================
            {
                "section_id": "lis_01_rec_01",
                "section_order": 1,
                "title": "Recording 1: Bicycle Rental Booking Inquiry",
                "audio_url": "data/audio/listening_test1_sec1.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Note/Form Completion",
                    "#[Listening] Table Completion",
                ],
                "audioscript_text": (
                    "[00:05] Agent: Good morning, Peak Bike Rentals, how can I help you today?\n"
                    "[00:10] Jenny: Hello! I'd like to hire a bicycle for next weekend, please.\n"
                    "[00:15] Agent: Certainly! May I take your name first?\n"
                    "[00:18] Jenny: Yes, it's Jenny Cooper. That's J-E-N-N-Y.\n"
                    "[00:25] Agent: Great, Jenny. And when exactly would you need the bicycle?\n"
                    "[00:30] Jenny: Well, I originally thought about the 14th, but let's make it the 15th of October, as my train arrives late on Friday.\n"
                    "[00:38] Agent: Perfect, starting Saturday the 15th. What type of bike are you looking for? We have road bikes, electric bikes, and mountain bikes.\n"
                    "[00:46] Jenny: We're planning to cycle around the lake trails in the national park, so definitely a mountain bike with good suspension.\n"
                    "[00:54] Agent: Excellent choice. Could I also have a contact telephone number?\n"
                    "[00:58] Jenny: Sure, my mobile number is 07955 32189.\n"
                    "[01:05] Agent: 07955 32189, got it. How would you like to pay? We accept card, online transfer, or cash on arrival.\n"
                    "[01:12] Jenny: I prefer paying by cash when I come to pick up the bike.\n"
                    "[01:25] Agent: Excellent. Now let me run through our rental packages and inclusions in this table.\n"
                    "[01:32] Agent: All rentals automatically include a safety helmet free of charge, fitted to your size.\n"
                    "[01:42] Jenny: That is great. Is there any refundable security deposit required on pickup?\n"
                    "[01:48] Agent: Yes, for mountain bikes, the refundable deposit is thirty-five pounds.\n"
                    "[01:55] Jenny: 35 pounds, noted. And does the bike come with any anti-theft equipment?\n"
                    "[02:02] Agent: Absolutely, every bike comes equipped with a heavy-duty combination lock.\n"
                    "[02:10] Jenny: Wonderful. Where is the designated drop-off point if we finish our trip in the city center?\n"
                    "[02:18] Agent: You can return the bike directly to our return booth right next to the central railway station.\n"
                    "[02:28] Jenny: Fantastic. What about insurance in case of accidental damage or punctures?\n"
                    "[02:35] Agent: We offer comprehensive insurance coverage for just 5 pounds extra per day.\n"
                    "[02:42] Jenny: That sounds very reasonable. Please include the insurance as well. Thank you!"
                ),
                "questions": [
                    {
                        "id": "lis_01_q01",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "First name of customer: ...",
                        "options": {},
                        "correct_answers": ["Jenny", "jenny"],
                        "explanation": "Tại [00:18], khách hàng đánh vần rõ tên của mình: 'Yes, it's Jenny Cooper. That's J-E-N-N-Y.'",
                        "timestamp": "00:18",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q02",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Date of bicycle hire: ... of October",
                        "options": {},
                        "correct_answers": ["15th", "15", "fifteenth"],
                        "explanation": "Bẫy tự sửa lời (self-correction) tại [00:30]: 'I originally thought about the 14th, but let's make it the 15th of October'. Đáp án đúng là ngày 15.",
                        "timestamp": "00:30",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q03",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Type of bike chosen: ... bike",
                        "options": {},
                        "correct_answers": ["mountain", "mountain bike"],
                        "explanation": "Tại [00:46], khách hàng nói: 'so definitely a mountain bike with good suspension.'",
                        "timestamp": "00:46",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q04",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Contact phone number: ...",
                        "options": {},
                        "correct_answers": ["0795532189", "07955 32189", "07955-32189"],
                        "explanation": "Tại [00:58], khách hàng cung cấp số điện thoại: 'my mobile number is 07955 32189'.",
                        "timestamp": "00:58",
                        "word_limit": 2,
                    },
                    {
                        "id": "lis_01_q05",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Payment method: Pay by ... on arrival",
                        "options": {},
                        "correct_answers": ["cash", "by cash"],
                        "explanation": "Tại [01:12], khách hàng nêu rõ: 'I prefer paying by cash when I come to pick up the bike.'",
                        "timestamp": "01:12",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q06",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Complimentary safety item included: a ...",
                        "options": {},
                        "correct_answers": ["helmet", "safety helmet"],
                        "explanation": "Tại [01:32], nhân viên nói: 'All rentals automatically include a safety helmet free of charge'.",
                        "timestamp": "01:32",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q07",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Refundable security deposit: £...",
                        "options": {},
                        "correct_answers": ["35", "thirty-five", "thirty five"],
                        "explanation": "Tại [01:48], nhân viên xác nhận: 'the refundable deposit is thirty-five pounds.'",
                        "timestamp": "01:48",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q08",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Anti-theft equipment provided: combination ...",
                        "options": {},
                        "correct_answers": ["lock", "heavy-duty lock"],
                        "explanation": "Tại [02:02], nhân viên nêu: 'every bike comes equipped with a heavy-duty combination lock.'",
                        "timestamp": "02:02",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q09",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "City centre drop-off location: next to the railway ...",
                        "options": {},
                        "correct_answers": ["station", "railway station"],
                        "explanation": "Tại [02:18], nhân viên hướng dẫn: 'our return booth right next to the central railway station.'",
                        "timestamp": "02:18",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q10",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Optional daily protection cover: comprehensive ...",
                        "options": {},
                        "correct_answers": ["insurance", "insurance coverage"],
                        "explanation": "Tại [02:35], nhân viên thông báo: 'We offer comprehensive insurance coverage for just 5 pounds extra per day.'",
                        "timestamp": "02:35",
                        "word_limit": 1,
                    },
                ],
            },
            # =================================================================
            # RECORDING 2: 10 câu hỏi
            # Tags: #[Listening] Matching
            # =================================================================
            {
                "section_id": "lis_01_rec_02",
                "section_order": 2,
                "title": "Recording 2: Oakwood Community Center Facilities & Activities Tour",
                "audio_url": "data/audio/listening_test1_sec2.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Matching",
                ],
                "audioscript_text": (
                    "[00:00] Guide: Welcome everyone to the newly renovated Oakwood Community Center.\n"
                    "[00:15] Guide: Let me introduce the main features of our five primary facility zones.\n"
                    "[00:25] Guide: First, the Indoor Heated Swimming Pool. Children under 5 enjoy completely free admission when accompanied by an adult.\n"
                    "[00:40] Guide: Second, our Fitness & Yoga Studio. Because of high demand, all participants must book sessions in advance via our mobile app.\n"
                    "[00:55] Guide: Third, the Outdoor Tennis Courts. These courts are illuminated and available strictly on weekends for public recreational use.\n"
                    "[01:10] Guide: Fourth, the Community Art Workshop. This creative space is exclusively dedicated to senior citizens and local students during weekdays.\n"
                    "[01:25] Guide: Finally, the Main Auditorium. Please take note that it is currently closed for acoustic upgrades and under renovation until next month.\n"
                    "[01:45] Guide: Now, moving to our weekly activity schedule:\n"
                    "[01:55] Guide: On Mondays, we host the Healthy Cooking Club at 10 AM in the kitchen.\n"
                    "[02:08] Guide: Wednesdays are reserved for the Guided Nature Walk around the lake trails starting at 9 AM.\n"
                    "[02:20] Guide: Fridays feature the Senior Social Tea Dance in the lounge.\n"
                    "[02:32] Guide: Saturdays are our busiest days with the Youth Badminton League running all afternoon.\n"
                    "[02:45] Guide: And Sundays conclude with the Family Gardening Workshop in the community greenhouse."
                ),
                "questions": [
                    {
                        "id": "lis_01_q11",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Indoor Heated Swimming Pool - Match with policy:",
                        "options": {
                            "A": "Free access for children under 5",
                            "B": "Available strictly on weekends",
                            "C": "Requires prior mobile app booking",
                            "D": "Under renovation until next month",
                            "E": "Exclusively for seniors and students",
                        },
                        "correct_answers": ["A"],
                        "explanation": "Tại [00:25], hướng dẫn viên nói: 'Children under 5 enjoy completely free admission when accompanied by an adult.'",
                        "timestamp": "00:25",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q12",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Fitness & Yoga Studio - Match with policy:",
                        "options": {
                            "A": "Free access for children under 5",
                            "B": "Available strictly on weekends",
                            "C": "Requires prior mobile app booking",
                            "D": "Under renovation until next month",
                            "E": "Exclusively for seniors and students",
                        },
                        "correct_answers": ["C"],
                        "explanation": "Tại [00:40], hướng dẫn viên nói: 'all participants must book sessions in advance via our mobile app.'",
                        "timestamp": "00:40",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q13",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Outdoor Tennis Courts - Match with policy:",
                        "options": {
                            "A": "Free access for children under 5",
                            "B": "Available strictly on weekends",
                            "C": "Requires prior mobile app booking",
                            "D": "Under renovation until next month",
                            "E": "Exclusively for seniors and students",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [00:55], hướng dẫn viên nói: 'available strictly on weekends for public recreational use.'",
                        "timestamp": "00:55",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q14",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Community Art Workshop - Match with policy:",
                        "options": {
                            "A": "Free access for children under 5",
                            "B": "Available strictly on weekends",
                            "C": "Requires prior mobile app booking",
                            "D": "Under renovation until next month",
                            "E": "Exclusively for seniors and students",
                        },
                        "correct_answers": ["E"],
                        "explanation": "Tại [01:10], hướng dẫn viên nói: 'exclusively dedicated to senior citizens and local students during weekdays.'",
                        "timestamp": "01:10",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q15",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Main Auditorium - Match with policy:",
                        "options": {
                            "A": "Free access for children under 5",
                            "B": "Available strictly on weekends",
                            "C": "Requires prior mobile app booking",
                            "D": "Under renovation until next month",
                            "E": "Exclusively for seniors and students",
                        },
                        "correct_answers": ["D"],
                        "explanation": "Tại [01:25], hướng dẫn viên nói: 'currently closed for acoustic upgrades and under renovation until next month.'",
                        "timestamp": "01:25",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q16",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Healthy Cooking Club - Match with the day of the week:",
                        "options": {
                            "A": "Monday",
                            "B": "Wednesday",
                            "C": "Friday",
                            "D": "Saturday",
                            "E": "Sunday",
                        },
                        "correct_answers": ["A", "Monday"],
                        "explanation": "Tại [01:55], người nói nêu rõ: 'On Mondays, we host the Healthy Cooking Club at 10 AM'.",
                        "timestamp": "01:55",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q17",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Guided Nature Walk - Match with the day of the week:",
                        "options": {
                            "A": "Monday",
                            "B": "Wednesday",
                            "C": "Friday",
                            "D": "Saturday",
                            "E": "Sunday",
                        },
                        "correct_answers": ["B", "Wednesday"],
                        "explanation": "Tại [02:08], người nói nêu: 'Wednesdays are reserved for the Guided Nature Walk around the lake trails'.",
                        "timestamp": "02:08",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q18",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Senior Social Tea Dance - Match with the day of the week:",
                        "options": {
                            "A": "Monday",
                            "B": "Wednesday",
                            "C": "Friday",
                            "D": "Saturday",
                            "E": "Sunday",
                        },
                        "correct_answers": ["C", "Friday"],
                        "explanation": "Tại [02:20], người nói nêu: 'Fridays feature the Senior Social Tea Dance in the lounge.'",
                        "timestamp": "02:20",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q19",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Youth Badminton League - Match with the day of the week:",
                        "options": {
                            "A": "Monday",
                            "B": "Wednesday",
                            "C": "Friday",
                            "D": "Saturday",
                            "E": "Sunday",
                        },
                        "correct_answers": ["D", "Saturday"],
                        "explanation": "Tại [02:32], người nói nêu: 'Saturdays are our busiest days with the Youth Badminton League running all afternoon.'",
                        "timestamp": "02:32",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q20",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "Family Gardening Workshop - Match with the day of the week:",
                        "options": {
                            "A": "Monday",
                            "B": "Wednesday",
                            "C": "Friday",
                            "D": "Saturday",
                            "E": "Sunday",
                        },
                        "correct_answers": ["E", "Sunday"],
                        "explanation": "Tại [02:45], người nói kết luận: 'And Sundays conclude with the Family Gardening Workshop in the community greenhouse.'",
                        "timestamp": "02:45",
                        "word_limit": 1,
                    },
                ],
            },
            # =================================================================
            # RECORDING 3: 10 câu hỏi
            # Tags: #[Listening] Matching, #[Listening] Map/Plan/Diagram Labelling
            # =================================================================
            {
                "section_id": "lis_01_rec_03",
                "section_order": 3,
                "title": "Recording 3: Academic Tutorial on Offshore Wind Farm Engineering",
                "audio_url": "data/audio/listening_test1_sec3.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Matching",
                    "#[Listening] Map/Plan/Diagram Labelling",
                ],
                "audioscript_text": (
                    "[00:00] Tutor: Come in, Mark and Sarah. How is your project on offshore wind energy coming along?\n"
                    "[00:10] Mark: We need to finalize who is taking responsibility for the upcoming presentation milestones.\n"
                    "[00:20] Sarah: I will handle the background literature review on aerodynamic efficiency.\n"
                    "[00:32] Mark: That frees me up to collect and analyze turbine performance data from the North Sea test site.\n"
                    "[00:44] Sarah: For formulating the statistical predictive model, I think we should definitely collaborate and do that together.\n"
                    "[00:56] Tutor: Good idea. And the environmental impact chapter?\n"
                    "[01:05] Sarah: I have already gathered marine ecology sources, so I'll write that draft alone.\n"
                    "[01:15] Mark: And I will take charge of designing the final visual slide presentation and infographic diagrams.\n"
                    "[01:30] Tutor: Now look at this engineering schematic diagram of an offshore wind turbine structure.\n"
                    "[01:40] Tutor: At the top of the tower, letter A represents the nacelle, housing the gearbox and generator.\n"
                    "[01:52] Mark: And letter B marks the aerodynamic rotor blades that capture kinetic wind energy.\n"
                    "[02:05] Tutor: Exactly. Moving below the water surface, letter C shows the heavy monopile foundation anchored into the seabed.\n"
                    "[02:18] Sarah: Letter D indicates the high-voltage subsea power cable carrying electricity back to shore.\n"
                    "[02:30] Tutor: Correct, and letter E at the base of the cluster is the offshore transformer substation where voltage is stepped up."
                ),
                "questions": [
                    {
                        "id": "lis_01_q21",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "Literature review on aerodynamic efficiency - Assigned to:",
                        "options": {
                            "A": "Sarah",
                            "B": "Mark",
                            "C": "Both Sarah and Mark",
                        },
                        "correct_answers": ["A", "Sarah"],
                        "explanation": "Tại [00:20], Sarah nói: 'I will handle the background literature review on aerodynamic efficiency.'",
                        "timestamp": "00:20",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q22",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "Turbine performance data analysis - Assigned to:",
                        "options": {
                            "A": "Sarah",
                            "B": "Mark",
                            "C": "Both Sarah and Mark",
                        },
                        "correct_answers": ["B", "Mark"],
                        "explanation": "Tại [00:32], Mark nói: 'That frees me up to collect and analyze turbine performance data'.",
                        "timestamp": "00:32",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q23",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "Statistical predictive model formulation - Assigned to:",
                        "options": {
                            "A": "Sarah",
                            "B": "Mark",
                            "C": "Both Sarah and Mark",
                        },
                        "correct_answers": ["C", "Both Sarah and Mark"],
                        "explanation": "Tại [00:44], Sarah đề xuất: 'we should definitely collaborate and do that together.'",
                        "timestamp": "00:44",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q24",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "Environmental impact draft - Assigned to:",
                        "options": {
                            "A": "Sarah",
                            "B": "Mark",
                            "C": "Both Sarah and Mark",
                        },
                        "correct_answers": ["A", "Sarah"],
                        "explanation": "Tại [01:05], Sarah nói: 'I'll write that draft alone.'",
                        "timestamp": "01:05",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q25",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "Final slide presentation and infographics - Assigned to:",
                        "options": {
                            "A": "Sarah",
                            "B": "Mark",
                            "C": "Both Sarah and Mark",
                        },
                        "correct_answers": ["B", "Mark"],
                        "explanation": "Tại [01:15], Mark nói: 'And I will take charge of designing the final visual slide presentation'.",
                        "timestamp": "01:15",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q26",
                        "section_order": 3,
                        "type": "MAP_PLAN_DIAGRAM_LABELLING",
                        "stem": "Diagram Label A (Housing housing gearbox and generator): ...",
                        "options": {},
                        "correct_answers": ["nacelle", "the nacelle"],
                        "explanation": "Tại [01:40], giảng viên chỉ rõ: 'At the top of the tower, letter A represents the nacelle'.",
                        "timestamp": "01:40",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q27",
                        "section_order": 3,
                        "type": "MAP_PLAN_DIAGRAM_LABELLING",
                        "stem": "Diagram Label B (Components capturing kinetic wind energy): ...",
                        "options": {},
                        "correct_answers": ["rotor blades", "blades"],
                        "explanation": "Tại [01:52], Mark giải thích: 'letter B marks the aerodynamic rotor blades'.",
                        "timestamp": "01:52",
                        "word_limit": 2,
                    },
                    {
                        "id": "lis_01_q28",
                        "section_order": 3,
                        "type": "MAP_PLAN_DIAGRAM_LABELLING",
                        "stem": "Diagram Label C (Underwater structure anchored into seabed): ...",
                        "options": {},
                        "correct_answers": ["monopile foundation", "seabed foundation", "foundation"],
                        "explanation": "Tại [02:05], giảng viên mô tả: 'letter C shows the heavy monopile foundation anchored into the seabed.'",
                        "timestamp": "02:05",
                        "word_limit": 2,
                    },
                    {
                        "id": "lis_01_q29",
                        "section_order": 3,
                        "type": "MAP_PLAN_DIAGRAM_LABELLING",
                        "stem": "Diagram Label D (Conducting electricity back to shore): ...",
                        "options": {},
                        "correct_answers": ["subsea cable", "power cable", "subsea power cable"],
                        "explanation": "Tại [02:18], Sarah chỉ ra: 'Letter D indicates the high-voltage subsea power cable'.",
                        "timestamp": "02:18",
                        "word_limit": 2,
                    },
                    {
                        "id": "lis_01_q30",
                        "section_order": 3,
                        "type": "MAP_PLAN_DIAGRAM_LABELLING",
                        "stem": "Diagram Label E (Base installation where voltage is stepped up): transformer ...",
                        "options": {},
                        "correct_answers": ["substation", "transformer substation"],
                        "explanation": "Tại [02:30], giảng viên kết luận: 'letter E at the base of the cluster is the offshore transformer substation'.",
                        "timestamp": "02:30",
                        "word_limit": 1,
                    },
                ],
            },
            # =================================================================
            # RECORDING 4: 10 câu hỏi
            # Tags: #[Listening] Note/Form Completion
            # =================================================================
            {
                "section_id": "lis_01_rec_04",
                "section_order": 4,
                "title": "Recording 4: Academic Lecture on Marine Biodiversity & Conservation Technologies",
                "audio_url": "data/audio/listening_test1_sec4.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Note/Form Completion",
                ],
                "audioscript_text": (
                    "[00:00] Lecturer: Good morning, ladies and gentlemen. In today's lecture on oceanography and marine conservation, we will explore recent technological breakthroughs in monitoring pelagic ecosystems.\n"
                    "[00:20] Lecturer: The primary driver destabilizing tropical habitats is the gradual rise in sea surface temperature.\n"
                    "[00:35] Lecturer: This thermal stress directly triggers massive bleaching events among shallow-water coral colonies.\n"
                    "[00:50] Lecturer: Concurrently, chemical alterations alter water salinity, disrupting the osmotic balance of coastal larvae.\n"
                    "[01:05] Lecturer: To assess these impacts, marine biologists closely track the annual migration routes of apex predators.\n"
                    "[01:20] Lecturer: Researchers now rely on miniaturized satellite transmitters attached to dorsal fins to map coordinate pathways in real time.\n"
                    "[01:38] Lecturer: In addition, passive acoustic hydrophone arrays are deployed across trenches to record underwater vocalizations and identify species density.\n"
                    "[01:55] Lecturer: Unfortunately, the greatest human-induced threat to cetaceans remains acoustic pollution generated by commercial shipping vessels.\n"
                    "[02:12] Lecturer: Effective conservation requires establishing designated marine sanctuaries where all extractive activities are prohibited.\n"
                    "[02:28] Lecturer: Furthermore, regulating commercial fisheries with strict quota enforcement prevents food chain collapse.\n"
                    "[02:45] Lecturer: Ultimately, preserving pelagic ecosystems demands robust international cooperation and binding treaty commitments."
                ),
                "questions": [
                    {
                        "id": "lis_01_q31",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Key threat: Gradual increase in ocean surface ...",
                        "options": {},
                        "correct_answers": ["temperature", "water temperature"],
                        "explanation": "Tại [00:20], giảng viên nhấn mạnh: 'primary driver destabilizing tropical habitats is the gradual rise in sea surface temperature.'",
                        "timestamp": "00:20",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q32",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Severe damage observed in shallow-water ... colonies",
                        "options": {},
                        "correct_answers": ["coral", "coral reef"],
                        "explanation": "Tại [00:35], giảng viên nêu: 'massive bleaching events among shallow-water coral colonies.'",
                        "timestamp": "00:35",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q33",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Chemical fluctuations lead to changes in ocean ...",
                        "options": {},
                        "correct_answers": ["salinity", "water salinity"],
                        "explanation": "Tại [00:50], giảng viên nói: 'chemical alterations alter water salinity, disrupting the osmotic balance'.",
                        "timestamp": "00:50",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q34",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Scientists monitor the seasonal ... routes of large marine predators",
                        "options": {},
                        "correct_answers": ["migration", "migration routes"],
                        "explanation": "Tại [01:05], giảng viên giải thích: 'marine biologists closely track the annual migration routes of apex predators.'",
                        "timestamp": "01:05",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q35",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Transmitters tracking animals are linked to ... systems",
                        "options": {},
                        "correct_answers": ["satellite", "satellites"],
                        "explanation": "Tại [01:20], giảng viên nêu: 'rely on miniaturized satellite transmitters attached to dorsal fins'.",
                        "timestamp": "01:20",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q36",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Species density measured using underwater ... hydrophones",
                        "options": {},
                        "correct_answers": ["acoustic", "passive acoustic"],
                        "explanation": "Tại [01:38], giảng viên nói: 'passive acoustic hydrophone arrays are deployed across trenches'.",
                        "timestamp": "01:38",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q37",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Major danger from commercial shipping: acoustic ...",
                        "options": {},
                        "correct_answers": ["pollution", "noise pollution"],
                        "explanation": "Tại [01:55], giảng viên phân tích: 'greatest human-induced threat to cetaceans remains acoustic pollution'.",
                        "timestamp": "01:55",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q38",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Habitat protection requires setting up marine ...",
                        "options": {},
                        "correct_answers": ["sanctuaries", "reserves", "marine sanctuaries"],
                        "explanation": "Tại [02:12], giảng viên chỉ rõ: 'establishing designated marine sanctuaries where all extractive activities are prohibited.'",
                        "timestamp": "02:12",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q39",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Enforcing catch quotas on commercial ... prevents ecosystem collapse",
                        "options": {},
                        "correct_answers": ["fisheries", "fishing fleets"],
                        "explanation": "Tại [02:28], giảng viên nói: 'regulating commercial fisheries with strict quota enforcement'.",
                        "timestamp": "02:28",
                        "word_limit": 1,
                    },
                    {
                        "id": "lis_01_q40",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Global success depends on effective international ...",
                        "options": {},
                        "correct_answers": ["cooperation", "collaboration"],
                        "explanation": "Tại [02:45], giảng viên kết luận: 'demands robust international cooperation and binding treaty commitments.'",
                        "timestamp": "02:45",
                        "word_limit": 1,
                    },
                ],
            },
        ],
    }

    # Backup exam 02 (2 sections)
    exam_02 = {
        "id": "listening_ielts_02",
        "title": "IELTS Academic Listening Simulation - Practice Test 2",
        "category": "IELTS Academic",
        "time_limit_minutes": 30,
        "sections": [
            {
                "section_id": "sec_02_rec_01",
                "section_order": 1,
                "title": "Recording 1: Student Accommodation Inquiry",
                "audio_url": "data/audio/listening_test2_sec1.mp3",
                "question_count": 5,
                "tags": ["#[Listening] Note/Form Completion"],
                "audioscript_text": "[00:00] Officer: Student housing office, how can I assist you?",
                "questions": [
                    {
                        "id": "lis_02_q01",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Type of room required: ... room",
                        "options": {},
                        "correct_answers": ["single", "single room"],
                        "explanation": "Sinh viên muốn đặt phòng đơn.",
                        "timestamp": "00:15",
                        "word_limit": 1,
                    }
                ],
            }
        ],
    }

    data = [exam_01, exam_02]
    out_path = Path("data/listening_bank.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Successfully generated {out_path} with {len(exam_01['sections'])} sections and 40 questions.")


if __name__ == "__main__":
    generate_listening_bank()
