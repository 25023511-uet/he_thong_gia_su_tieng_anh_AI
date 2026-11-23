import json
import os
import re
import pypdf

reader = pypdf.PdfReader('data/reading_material.pdf')

def clean_noise(text: str) -> str:
    cleaned = re.sub(r'IELTS Fighter[^\n]*\n?', '', text)
    cleaned = re.sub(r'Website:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Hotline:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Fanpage:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Group:[^\n]*\n?', '', cleaned)
    return cleaned.strip()

# Trích xuất văn bản từ PDF
# Test 1 Passage 1: pages 3-6 (0-indexed 2 to 5)
raw_p1 = clean_noise('\n'.join([reader.pages[i].extract_text() for i in range(2, 6)]))
p1_match = re.search(r'(The nature of Yawning.*?)(?=(Questions? \d+|Read paragraphs|$))', raw_p1, re.DOTALL)
p1_passage = p1_match.group(1).strip() if p1_match else raw_p1[:4000]

# Test 2 Passage 2: pages 20-23 (0-indexed 19 to 23)
raw_p2 = clean_noise('\n'.join([reader.pages[i].extract_text() for i in range(19, 24)]))
p2_match = re.search(r'(Follow your nose\s+A\..*?G\..*?)(?=(Questions? \d+|Match each|$))', raw_p2, re.DOTALL)
p2_passage = p2_match.group(1).strip() if p2_match else raw_p2[:4000]

# Test 1 Passage 3: pages 11-15 (0-indexed 10 to 14)
raw_p3 = clean_noise('\n'.join([reader.pages[i].extract_text() for i in range(10, 15)]))
p3_match = re.search(r'(READING PASSAGE 3.*?History of telegraph in communication.*?)(?=(Questions? \d+|Answer the questions|$))', raw_p3, re.DOTALL)
p3_passage = p3_match.group(1).strip() if p3_match else raw_p3[:4000]

# 13 câu hỏi Passage 1
p1_questions = [
    {
        "id": "t1_p1_q1",
        "type": "MATCHING_INFORMATION",
        "stem": "Which paragraph mentions that humans' imagination can trigger yawning?",
        "options": {"A": "Paragraph A", "B": "Paragraph B", "C": "Paragraph C", "D": "Paragraph D"},
        "correct_option": "C",
        "explanation": "Đoạn C giải thích hiện tượng lây truyền ngáp tâm lý ở người: chỉ cần đọc hoặc tưởng tượng về ngáp cũng khiến người ta ngáp theo."
    },
    {
        "id": "t1_p1_q2",
        "type": "MATCHING_INFORMATION",
        "stem": "Which paragraph shows that yawning is closely related to social interactions/occupations?",
        "options": {"A": "Paragraph A", "B": "Paragraph B", "C": "Paragraph C", "D": "Paragraph D"},
        "correct_option": "D",
        "explanation": "Đoạn D phân tích sự gắn kết xã hội và mối quan hệ giữa tiếng ngáp với các tương tác đồng cảm."
    },
    {
        "id": "t1_p1_q3",
        "type": "MATCHING_INFORMATION",
        "stem": "Which paragraph provides an overview of the latest research in yawning?",
        "options": {"A": "Paragraph A", "B": "Paragraph B", "C": "Paragraph C", "D": "Paragraph D"},
        "correct_option": "A",
        "explanation": "Đoạn A mở đầu tổng quan các khám phá khoa học mới nhất về tiếng ngáp vượt ngoài sự mệt mỏi hay buồn ngủ đơn thuần."
    },
    {
        "id": "t1_p1_q4",
        "type": "MATCHING_INFORMATION",
        "stem": "Which paragraph states that yawning is used to regulate brain temperature?",
        "options": {"A": "Paragraph A", "B": "Paragraph B", "C": "Paragraph C", "D": "Paragraph D"},
        "correct_option": "B",
        "explanation": "Đoạn B trình bày giả thuyết của ĐH Albany: dòng máu mát được đưa lên não khi ngáp để duy trì hiệu suất tâm thần tối ưu."
    },
    {
        "id": "t1_p1_q5",
        "type": "MATCHING_INFORMATION",
        "stem": "Which paragraph mentions scientists discovering evidence disproving the early understanding of yawning?",
        "options": {"A": "Paragraph A", "B": "Paragraph B", "C": "Paragraph C", "D": "Paragraph D"},
        "correct_option": "B",
        "explanation": "Đoạn B bác bỏ lý thuyết cổ điển cho rằng ngáp để bù đắp nồng độ oxy thấp trong máu."
    },
    {
        "id": "t1_p1_q6",
        "type": "MATCHING_FEATURES",
        "stem": "There is no gender difference in the cause of yawning.",
        "options": {"A": "University of Albany", "B": "University of Leeds", "C": "University of London", "D": "Harvard University"},
        "correct_option": "B",
        "explanation": "Nghiên cứu của University of Leeds (Đoạn D) xác nhận tỷ lệ lây ngáp không có sự khác biệt giữa hai giới tính."
    },
    {
        "id": "t1_p1_q7",
        "type": "MATCHING_FEATURES",
        "stem": "People with certain disorders (e.g., autism) are less likely to be affected by other people yawning.",
        "options": {"A": "University of Albany", "B": "University of Leeds", "C": "University of London", "D": "Oxford University"},
        "correct_option": "C",
        "explanation": "Nghiên cứu của Atsushi Senju tại University of London (Đoạn E) trên trẻ tự kỷ cho thấy sự giảm sút rõ rệt của phản xạ ngáp lây."
    },
    {
        "id": "t1_p1_q8",
        "type": "MATCHING_FEATURES",
        "stem": "Yawning is associated with the way people breathe and regulate brain cooling.",
        "options": {"A": "University of Albany", "B": "University of Leeds", "C": "University of London", "D": "Cambridge University"},
        "correct_option": "A",
        "explanation": "Đoạn B trích dẫn nghiên cứu của University of Albany về cơ chế làm mát não."
    },
    {
        "id": "t1_p1_q9",
        "type": "MATCHING_FEATURES",
        "stem": "People who are trained or have higher capacity to feel empathy for others are more likely to yawn.",
        "options": {"A": "University of Albany", "B": "University of Leeds", "C": "University of London", "D": "Yale University"},
        "correct_option": "B",
        "explanation": "Các nhà nghiên cứu tại University of Leeds kết luận khả năng lây ngáp tỉ lệ thuận với chỉ số đồng cảm tâm lý."
    },
    {
        "id": "t1_p1_q10",
        "type": "SHORT_ANSWER",
        "stem": "Another theory shows that yawning is used for [10] individuals into a tighter social unit.",
        "options": {"A": "bonding", "B": "protecting", "C": "separating", "D": "training"},
        "correct_option": "A",
        "explanation": "Đoạn F trích: 'bonding members of a group into a more unit one' -> Từ cần điền là 'bonding'."
    },
    {
        "id": "t1_p1_q11",
        "type": "SHORT_ANSWER",
        "stem": "Alternatively, yawning can help increase alertness of group members in case [11] is close.",
        "options": {"A": "food", "B": "danger", "C": "weather", "D": "predator"},
        "correct_option": "B",
        "explanation": "Đoạn F: 'reminding the others to stay alert when danger comes' -> Từ cần điền là 'danger'."
    },
    {
        "id": "t1_p1_q12",
        "type": "SHORT_ANSWER",
        "stem": "Yawning signals that a member of the group needs some [12] and requires others to stay aware.",
        "options": {"A": "food", "B": "water", "C": "rest", "D": "help"},
        "correct_option": "C",
        "explanation": "Đoạn F: 'Hey, I need some rest, you stay awake' -> Từ cần điền là 'rest'."
    },
    {
        "id": "t1_p1_q13",
        "type": "SHORT_ANSWER",
        "stem": "This theory proves that yawning comes from the [13] of early humans to be physically ready.",
        "options": {"A": "instinct", "B": "evolution", "C": "reaction", "D": "habit"},
        "correct_option": "B",
        "explanation": "Đoạn F: 'yawning comes from the evolution of early humans' -> Từ cần điền là 'evolution'."
    }
]

# 13 câu hỏi Passage 2
p2_questions = [
    {
        "id": "t1_p2_q14",
        "type": "MATCHING_HEADINGS",
        "stem": "Choose the correct heading for Paragraph A:",
        "options": {"A": "i - Remembering the past", "B": "ii - Painful memories", "C": "iii - Alarm signal", "D": "ix - Conflicting views"},
        "correct_option": "D",
        "explanation": "Đoạn A nêu hai luồng quan điểm mâu thuẫn về hiệu quả của aromatherapy: niềm tin lâm sàng đối lập với bằng chứng khoa học (Conflicting views)."
    },
    {
        "id": "t1_p2_q15",
        "type": "MATCHING_HEADINGS",
        "stem": "Choose the correct heading for Paragraph C:",
        "options": {"A": "iii - Originally an alarm signal", "B": "iv - Scent versus image", "C": "vii - Protection against risks", "D": "viii - Power of sight"},
        "correct_option": "A",
        "explanation": "Đoạn C giải thích nguồn gốc tiến hóa: khứu giác vốn là phản xạ sinh tồn cảnh báo nguy hiểm (Originally an alarm signal)."
    },
    {
        "id": "t1_p2_q16",
        "type": "MATCHING_HEADINGS",
        "stem": "Choose the correct heading for Paragraph D:",
        "options": {"A": "i - Remembering the past", "B": "ii - Bringing back painful memories", "C": "v - Checking evidence", "D": "vi - Reinforcing senses"},
        "correct_option": "B",
        "explanation": "Đoạn D phân tích việc mùi hương có thể gợi lại các ký ức chấn thương đau đớn (traumatic reminders - painful memories)."
    },
    {
        "id": "t1_p2_q17",
        "type": "MATCHING_HEADINGS",
        "stem": "Choose the correct heading for Paragraph E:",
        "options": {"A": "iv - Physical effects of scent", "B": "v - Checking unreliable evidence", "C": "vii - Protection against unperceived risks", "D": "ix - Conflicting views"},
        "correct_option": "C",
        "explanation": "Đoạn E nêu vai trò của khứu giác như giác quan bảo vệ khỏi các rủi ro vô hình (Protection against unperceived risks)."
    },
    {
        "id": "t1_p2_q18",
        "type": "MATCHING_HEADINGS",
        "stem": "Choose the correct heading for Paragraph G:",
        "options": {"A": "v - Checking evidence", "B": "vi - Reinforcing one sense with another", "C": "viii - Sight and sound", "D": "ix - Conflicting views"},
        "correct_option": "B",
        "explanation": "Đoạn G kết luận rằng sự phối hợp giác quan giúp não bộ nhận diện nhanh hơn (Reinforcing one sense with another)."
    },
    {
        "id": "t1_p2_q19",
        "type": "MATCHING_FEATURES",
        "stem": "Who discovered that pleasant smells counteract unpleasant recollections?",
        "options": {"A": "Rachel Herz", "B": "Eric Vermetten", "C": "Gil Morrot", "D": "Jay Gottfried"},
        "correct_option": "B",
        "explanation": "Bác sĩ tâm thần Eric Vermetten (Đoạn D) nghiên cứu tác động của mùi hương lên ký ức chấn thương."
    },
    {
        "id": "t1_p2_q20",
        "type": "MATCHING_FEATURES",
        "stem": "Who proved that emotion and olfaction evolved from the same brain area?",
        "options": {"A": "Rachel Herz", "B": "Eric Vermetten", "C": "Gil Morrot", "D": "Ray Dolan"},
        "correct_option": "A",
        "explanation": "Rachel Herz (Đoạn C) khẳng định cảm xúc và khứu giác về bản chất có cùng nguồn gốc não bộ."
    },
    {
        "id": "t1_p2_q21",
        "type": "MATCHING_FEATURES",
        "stem": "When people are given an odour and a picture to learn, the stimulus is stronger when senses combine.",
        "options": {"A": "Rachel Herz", "B": "Eric Vermetten", "C": "Gil Morrot", "D": "Jay Gottfried and Ray Dolan"},
        "correct_option": "D",
        "explanation": "Nghiên cứu của Jay Gottfried và Ray Dolan (Đoạn G) chứng minh hiệu ứng cộng hưởng giác quan."
    },
    {
        "id": "t1_p2_q22",
        "type": "MATCHING_FEATURES",
        "stem": "It is impossible to completely isolate smell from visual cues in human perception.",
        "options": {"A": "Rachel Herz", "B": "Gil Morrot", "C": "Eric Vermetten", "D": "Atsushi Senju"},
        "correct_option": "B",
        "explanation": "Thí nghiệm nhuộm rượu vang của Gil Morrot (Đoạn F) cho thấy thị giác chi phối khứu giác."
    },
    {
        "id": "t1_p2_q23",
        "type": "SUMMARY_COMPLETION",
        "stem": "In 2001, Gil Morrot tricked 54 students by secretly colouring white wine with an odourless [23] dye.",
        "options": {"A": "blue", "B": "yellow", "C": "red", "D": "green"},
        "correct_option": "C",
        "explanation": "Đoạn F: 'colouring a white wine with an odourless red dye' -> Đáp án là 'red' (C)."
    },
    {
        "id": "t1_p2_q24",
        "type": "SUMMARY_COMPLETION",
        "stem": "The students described the wine using terms alluding to its redness—qualities that are [24] rather than olfactory.",
        "options": {"A": "visual", "B": "auditory", "C": "tactile", "D": "emotional"},
        "correct_option": "A",
        "explanation": "Đoạn F: 'visual rather than olfactory qualities' -> Đáp án là 'visual' (A)."
    },
    {
        "id": "t1_p2_q25",
        "type": "MULTIPLE_CHOICE",
        "stem": "What is the mainstream scientific opinion regarding conventional aromatherapy for dementia?",
        "options": {
            "A": "Proven 100% effective in all clinical hospital trials.",
            "B": "It only works if strong synthetic chemicals are added.",
            "C": "People who feel it is effective largely believe it will work (placebo).",
            "D": "Doctors universally reject any form of sensory therapy."
        },
        "correct_option": "C",
        "explanation": "Đoạn A: 'systematic review... found almost no evidence... works only if you believe it will.'"
    },
    {
        "id": "t1_p2_q26",
        "type": "MULTIPLE_CHOICE",
        "stem": "What was the landmark finding about the evolution of the emotional center in the brain?",
        "options": {
            "A": "Visual cortex appeared billions of years before olfaction.",
            "B": "The emotional center literally grew out of the smell center.",
            "C": "Emotions are entirely independent of smell receptors.",
            "D": "Humans have lost all emotional response to scents."
        },
        "correct_option": "B",
        "explanation": "Đoạn C: 'The part of the brain that controls emotion literally grew out of the part of the brain that controls smell.'"
    }
]

# 14 câu hỏi Passage 3
p3_questions = [
    {
        "id": "t1_p3_q27",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "Nollet's electric shock experiment demonstrated that electricity propagates over long distances at high speed.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "A",
        "explanation": "Đoạn đầu bài đọc chỉ rõ thí nghiệm của Jean-Antoine Nollet truyền điện qua chuỗi người cùng phản ứng một lúc (YES/TRUE)."
    },
    {
        "id": "t1_p3_q28",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "Submarine telegraph cables required effective insulation materials to function in water.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "A",
        "explanation": "Bài đọc khẳng định việc đặt cáp ngầm dưới biển đòi hỏi chất cách điện đột phá như gutta percha (YES/TRUE)."
    },
    {
        "id": "t1_p3_q29",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "The British brothers John and Jacob Brett succeeded on their first cable attempt in 1850.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "B",
        "explanation": "Bài đọc nêu rõ: 'After the failure of their first cable in 1850...' -> Lần đầu thất bại, không phải thành công (NO/FALSE)."
    },
    {
        "id": "t1_p3_q30",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "All European governments funded telegraph lines equally in the 19th century.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "C",
        "explanation": "Bài viết không so sánh sự đóng góp tài chính đồng đều của các chính phủ châu Âu (NOT GIVEN)."
    },
    {
        "id": "t1_p3_q31",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "Telegraph repeater stations needed water supplies for their operating staff.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "A",
        "explanation": "Bài đọc ghi: 'the staff obviously had to have a supply of water' cho các trạm lặp (YES/TRUE)."
    },
    {
        "id": "t1_p3_q32",
        "type": "YES_NO_NOT_GIVEN",
        "stem": "The Overland Telegraph Line was completely destroyed during tropical storms in 1880.",
        "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
        "correct_option": "C",
        "explanation": "Không có thông tin nào khẳng định đường dây bị phá hủy hoàn toàn vào năm 1880 (NOT GIVEN)."
    },
    {
        "id": "t1_p3_q33",
        "type": "SHORT_ANSWER",
        "stem": "Why did early telegraph systems fail to come into common use initially? (Because they were too [33]).",
        "options": {"A": "costly", "B": "slow", "C": "dangerous", "D": "complex"},
        "correct_option": "A",
        "explanation": "Đáp án chính thức: 'costly' (quá tốn kém)."
    },
    {
        "id": "t1_p3_q34",
        "type": "SHORT_ANSWER",
        "stem": "What rubber-like latex material was discovered for insulating undersea cable?",
        "options": {"A": "gutta percha", "B": "plastic", "C": "silicone", "D": "vulcanite"},
        "correct_option": "A",
        "explanation": "Đáp án: 'gutta percha' (nhựa mủ cây gutta percha của vùng Malaysia)."
    },
    {
        "id": "t1_p3_q35",
        "type": "SHORT_ANSWER",
        "stem": "What heavy material pipe was used by British pioneers to increase the cable's weight in the sea?",
        "options": {"A": "lead pipe", "B": "iron pipe", "C": "copper pipe", "D": "steel pipe"},
        "correct_option": "A",
        "explanation": "Đáp án: 'lead pipe' (ống chì)."
    },
    {
        "id": "t1_p3_q36",
        "type": "SHORT_ANSWER",
        "stem": "What electrical property/resistance had to be minimized for signals across long cables?",
        "options": {"A": "voltage", "B": "impedance", "C": "current", "D": "wattage"},
        "correct_option": "B",
        "explanation": "Đáp án: 'impedance' (trở kháng)."
    },
    {
        "id": "t1_p3_q37",
        "type": "MULTIPLE_CHOICE",
        "stem": "Which US President sent the first transatlantic telegraph message to Queen Victoria in 1858?",
        "options": {"A": "Abraham Lincoln", "B": "James Buchanan", "C": "George Washington", "D": "Andrew Jackson"},
        "correct_option": "B",
        "explanation": "Đáp án chính thức: Tổng thống James Buchanan."
    },
    {
        "id": "t1_p3_q38",
        "type": "MULTIPLE_CHOICE",
        "stem": "What pack animal was crucially imported to transport telegraph poles and gear across the Australian desert?",
        "options": {"A": "Horses", "B": "Camels", "C": "Oxen", "D": "Elephants"},
        "correct_option": "B",
        "explanation": "Đáp án chính thức: 'camels' (lạc đà)."
    },
    {
        "id": "t1_p3_q39",
        "type": "MULTIPLE_CHOICE",
        "stem": "What extreme weather condition caused major construction halts in the tropical sections of the line?",
        "options": {"A": "Sandstorms", "B": "Tropical rains", "C": "Severe frost", "D": "Hailstorms"},
        "correct_option": "B",
        "explanation": "Đáp án chính thức: 'tropical rains' (mưa nhiệt đới lớn)."
    },
    {
        "id": "t1_p3_q40",
        "type": "MULTIPLE_CHOICE",
        "stem": "How long did it take for messages between London and Adelaide once the line was completed?",
        "options": {"A": "Several hours", "B": "Three weeks", "C": "Two months", "D": "Four days"},
        "correct_option": "A",
        "explanation": "Đáp án chính thức: 'several hours' (chỉ mất vài giờ so với nhiều tháng đường biển trước đó)."
    }
]

passages_data = [
    {
        "id": "reading_01",
        "passage_number": 1,
        "title": "Passage 1: Follow Your Nose - Olfaction, Memory and Emotion",
        "topic": "Sensory Science & Psychology",
        "level": "IELTS Academic (Band 6.5 - 8.0)",
        "question_count": 13,
        "tags": ["#[Reading] Summary Completion", "#[Reading] Matching Headings", "#[Reading] Matching Features"],
        "passage": p2_passage,
        "supported_types": ["MATCHING_HEADINGS", "MATCHING_FEATURES", "SUMMARY_COMPLETION", "MULTIPLE_CHOICE"],
        "questions": p2_questions
    },
    {
        "id": "reading_02",
        "passage_number": 2,
        "title": "Passage 2: The Nature of Yawning",
        "topic": "Evolutionary Biology & Cognitive Psychology",
        "level": "IELTS Academic (Band 6.0 - 7.5)",
        "question_count": 13,
        "tags": ["#[Reading] Multiple Choice", "#[Reading] Matching Features", "#[Reading] Short Answer"],
        "passage": p1_passage,
        "supported_types": ["MATCHING_INFORMATION", "MATCHING_FEATURES", "SHORT_ANSWER"],
        "questions": p1_questions
    },
    {
        "id": "reading_03",
        "passage_number": 3,
        "title": "Passage 3: History of Telegraph in Communication",
        "topic": "History of Technology & Engineering",
        "level": "IELTS Academic (Band 7.0 - 8.5)",
        "question_count": 14,
        "tags": ["#[Reading] Yes/No/Not Given", "#[Reading] Multiple Choice", "#[Reading] Matching Information to Paragraphs"],
        "passage": p3_passage,
        "supported_types": ["YES_NO_NOT_GIVEN", "SHORT_ANSWER", "MULTIPLE_CHOICE"],
        "questions": p3_questions
    }
]

full_test = {
    "id": "ielts_actual_test_01",
    "title": "IELTS Academic Reading Actual Test 01",
    "duration_minutes": 60,
    "total_questions": 40,
    "passages": passages_data
}

output_payload = {
    "tests": [full_test],
    "passages": passages_data
}

os.makedirs('data', exist_ok=True)
with open('data/reading_bank.json', 'w', encoding='utf-8') as f:
    json.dump(output_payload, f, ensure_ascii=False, indent=2)

print("Generated reading_bank.json with Full Test (40 questions across 3 passages)!")
