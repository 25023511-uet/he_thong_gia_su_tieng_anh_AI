import json
import os
import re

def clean_noise(text: str) -> str:
    cleaned = re.sub(r'IELTS Fighter[^\n]*\n?', '', text)
    cleaned = re.sub(r'Website:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Hotline:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Fanpage:[^\n]*\n?', '', cleaned)
    cleaned = re.sub(r'Group:[^\n]*\n?', '', cleaned)
    return cleaned.strip()

with open('t2_p2_raw.txt', 'r', encoding='utf-8') as f:
    raw_p1 = clean_noise(f.read())

with open('t1_p2_raw.txt', 'r', encoding='utf-8') as f:
    raw_p2 = clean_noise(f.read())

with open('t1_p1_raw.txt', 'r', encoding='utf-8') as f:
    raw_p3 = clean_noise(f.read())

# Tách riêng đoạn văn (Passage) của từng bài
# Bài 1: Follow your nose (Bắt đầu từ "Follow your nose" đến hết Paragraph G)
p1_match = re.search(r'(Follow your nose\s+A\..*?G\..*?)(?=(Questions? \d+|Match each|$))', raw_p1, re.DOTALL)
p1_passage = p1_match.group(1).strip() if p1_match else raw_p1[:4000]

# Bài 2: Water Treatment 2 : Reed Bed (Bắt đầu từ "Water Treatment" đến hết đoạn cuối)
p2_match = re.search(r'(Water Treatment 2\s*:?\s*Reed Bed.*?)(?=(Questions? \d+|TRUE if the statement|$))', raw_p2, re.DOTALL)
p2_passage = p2_match.group(1).strip() if p2_match else raw_p2[:4000]

# Bài 3: The nature of Yawning (Bắt đầu từ "The nature of Yawning" đến hết Paragraph F)
p3_match = re.search(r'(The nature of Yawning.*?)(?=(Questions? \d+|Read paragraphs|$))', raw_p3, re.DOTALL)
p3_passage = p3_match.group(1).strip() if p3_match else raw_p3[:4000]

reading_bank = [
    {
        "id": "reading_01",
        "title": "Follow your nose: Olfaction, Memory and Emotion",
        "topic": "Psychology & Sensory Science (IELTS Academic)",
        "level": "IELTS 6.5 - 7.5 (B2/C1)",
        "supported_types": ["MATCHING_HEADINGS", "MULTIPLE_CHOICE"],
        "passage": p1_passage,
        "questions": [
            {
                "id": "r1_q1",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Paragraph A:",
                "options": {
                    "A": "i - Remembering the past more clearly",
                    "B": "ii - Bringing back painful memories",
                    "C": "iii - Originally an alarm signal",
                    "D": "ix - Conflicting views"
                },
                "correct_option": "D",
                "explanation": "Đoạn A nêu bật hai luồng quan điểm trái ngược nhau (Conflicting views): một bên tin rằng liệu pháp mùi hương (aromatherapy) hỗ trợ điều trị sa sút trí tuệ, trong khi các đánh giá y khoa cho thấy hầu như không có bằng chứng lâm sàng chứng minh hiệu quả thực sự ngoài hiệu ứng giả dược."
            },
            {
                "id": "r1_q2",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Paragraph C:",
                "options": {
                    "A": "iii - Originally an alarm signal",
                    "B": "iv - The physical effects of scent versus image",
                    "C": "vii - Protection against unperceived risks",
                    "D": "viii - The overriding power of sight and sound"
                },
                "correct_option": "A",
                "explanation": "Đoạn C giải thích nguồn gốc tiến hóa của khứu giác: mùi hương ban đầu đóng vai trò như một kỹ năng sinh tồn thiết yếu, là tín hiệu cảnh báo để động vật tiếp cận hoặc tránh xa nguy hiểm ('because smell was initially a survival skill: a signal to approach or to avoid')."
            },
            {
                "id": "r1_q3",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Paragraph D:",
                "options": {
                    "A": "i - Remembering the past more clearly",
                    "B": "ii - Bringing back painful memories",
                    "C": "v - Checking unreliable evidence",
                    "D": "vi - Reinforcing one sense with another"
                },
                "correct_option": "B",
                "explanation": "Đoạn D phân tích chi tiết khả năng của mùi hương trong việc vô tình khơi gợi lại những ký ức chấn thương, đau đớn trong quá khứ của bệnh nhân tâm lý ('smells to act as traumatic reminders')."
            },
            {
                "id": "r1_q4",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Paragraph G:",
                "options": {
                    "A": "iv - The physical effects of scent versus image",
                    "B": "v - Checking unreliable evidence",
                    "C": "vi - Reinforcing one sense with another",
                    "D": "ix - Conflicting views"
                },
                "correct_option": "C",
                "explanation": "Đoạn G kết luận rằng việc kết hợp đồng thời kích thích khứu giác và thị giác giúp não bộ phản hồi nhanh và chính xác hơn, minh chứng cho sự củng cố qua lại giữa các giác quan ('Reinforcing one sense with another')."
            },
            {
                "id": "r1_q5",
                "type": "MULTIPLE_CHOICE",
                "stem": "According to the passage, what is the finding regarding the effectiveness of aromatherapy for dementia?",
                "options": {
                    "A": "It has been unequivocally proven to cure memory loss in all trials.",
                    "B": "It only works when administered in high-pressure medical environments.",
                    "C": "Evidence suggests it largely works if the patient believes it will work.",
                    "D": "Doctors strictly advise against using aromatherapy due to toxic chemicals."
                },
                "correct_option": "C",
                "explanation": "Đoạn A trích dẫn: 'systematic review of health care databases found almost no evidence... Other findings suggest that aromatherapy works only if you believe it will.'"
            },
            {
                "id": "r1_q6",
                "type": "MULTIPLE_CHOICE",
                "stem": "What is researcher Rachel Herz's key conclusion regarding human emotion and olfaction?",
                "options": {
                    "A": "Smell operates completely independently of all neurological emotions.",
                    "B": "The part of the brain that controls emotion literally grew out of the part controlling smell.",
                    "C": "Visual imagery is far more emotionally potent than olfactory triggers.",
                    "D": "Human olfactory capabilities have declined by 90% since early civilization."
                },
                "correct_option": "B",
                "explanation": "Đoạn C ghi rõ phát biểu của Rachel Herz: 'The part of the brain that controls emotion literally grew out of the part of the brain that controls smell.'"
            }
        ]
    },
    {
        "id": "reading_02",
        "title": "Water Treatment: The Reed Bed System",
        "topic": "Environmental Science & Ecology (IELTS Academic)",
        "level": "IELTS 6.0 - 7.0 (B2)",
        "supported_types": ["TRUE_FALSE_NOT_GIVEN", "MULTIPLE_CHOICE"],
        "passage": p2_passage,
        "questions": [
            {
                "id": "r2_q1",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "The reed bed system is a conventional method for water treatment in urban areas.",
                "options": {
                    "A": "TRUE",
                    "B": "FALSE",
                    "C": "NOT GIVEN"
                },
                "correct_option": "B",
                "explanation": "Bài đọc nêu rõ: 'The conventional mechanism of water purification used in big cities... is inappropriate in rural areas' và hệ thống bãi sậy (reed bed) là giải pháp thay thế dành cho khu vực nông thôn (rural), không phải phương pháp truyền thống ở đô thị (urban)."
            },
            {
                "id": "r2_q2",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "In the reed roots, there is a series of natural processes that help break down pollutants.",
                "options": {
                    "A": "TRUE",
                    "B": "FALSE",
                    "C": "NOT GIVEN"
                },
                "correct_option": "A",
                "explanation": "Đoạn 2 khẳng định: 'natural biological, physical and chemical processes interact with one another to degrade or remove a good range of pollutants.'"
            },
            {
                "id": "r2_q3",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Escherichia coli is the most difficult bacteria to eliminate in natural wastewater systems.",
                "options": {
                    "A": "TRUE",
                    "B": "FALSE",
                    "C": "NOT GIVEN"
                },
                "correct_option": "C",
                "explanation": "Bài viết có đề cập đến việc loại bỏ các loại vi khuẩn có hại, nhưng không có thông tin nào so sánh hay khẳng định E. coli là vi khuẩn 'khó tiêu diệt nhất' (most difficult)."
            },
            {
                "id": "r2_q4",
                "type": "MULTIPLE_CHOICE",
                "stem": "What is one of the primary advantages of the natural reed bed water purification system?",
                "options": {
                    "A": "It completely prevents regional flash flooding.",
                    "B": "It operates with low running costs compared to complex industrial plants.",
                    "C": "It can function even when completely frozen in polar climates.",
                    "D": "It produces drinking water within five seconds of entry."
                },
                "correct_option": "B",
                "explanation": "Hệ thống bãi lau sậy tự nhiên tận dụng cơ chế sinh thái học nên chi phí vận hành và bảo trì thấp hơn rất nhiều so với các nhà máy lọc hóa chất công nghiệp đắt đỏ."
            },
            {
                "id": "r2_q5",
                "type": "MULTIPLE_CHOICE",
                "stem": "How do common reeds enable micro-organisms to purify wastewater effectively?",
                "options": {
                    "A": "By transferring oxygen from leaves down through stems and rhizomes into the root system.",
                    "B": "By absorbing all liquid moisture directly into their foliage.",
                    "C": "By releasing natural chemical antibiotics into surrounding soil.",
                    "D": "By altering local atmospheric weather conditions."
                },
                "correct_option": "A",
                "explanation": "Đoạn 2 nêu rõ: 'The common reed has the ability to transfer oxygen from its leaves, down through its stem and rhizomes, and out via its root system... a very high population of microorganisms occurs.'"
            }
        ]
    },
    {
        "id": "reading_03",
        "title": "The Nature of Yawning: Biology and Social Psychology",
        "topic": "Evolutionary Biology & Cognitive Psychology (IELTS Academic)",
        "level": "IELTS 6.0 - 7.5 (B2/C1)",
        "supported_types": ["MATCHING_INFORMATION", "MATCHING_FEATURES", "MULTIPLE_CHOICE"],
        "passage": p3_passage,
        "questions": [
            {
                "id": "r3_q1",
                "type": "MATCHING_INFORMATION",
                "stem": "Which paragraph explains that humans' mere thoughts or imagination can trigger yawning?",
                "options": {
                    "A": "Paragraph A",
                    "B": "Paragraph B",
                    "C": "Paragraph C",
                    "D": "Paragraph D"
                },
                "correct_option": "C",
                "explanation": "Đoạn C phân tích hiện tượng lây truyền ngáp ở con người mang tính tâm lý sâu sắc: thậm chí việc đọc, nghĩ về hoặc tưởng tượng tiếng ngáp cũng có thể khiến người khác ngáp theo."
            },
            {
                "id": "r3_q2",
                "type": "MATCHING_INFORMATION",
                "stem": "Which paragraph mentions the theory that yawning regulates brain temperature?",
                "options": {
                    "A": "Paragraph A",
                    "B": "Paragraph B",
                    "C": "Paragraph C",
                    "D": "Paragraph E"
                },
                "correct_option": "B",
                "explanation": "Đoạn B trình bày cơ chế tản nhiệt não bộ: việc hít thở sâu và kéo dãn cơ hàm khi ngáp giúp đưa dòng máu mát hơn lên não nhằm duy trì hiệu suất hoạt động trí não tối ưu."
            },
            {
                "id": "r3_q3",
                "type": "MATCHING_INFORMATION",
                "stem": "Which paragraph discusses evidence disproving earlier traditional beliefs about yawning?",
                "options": {
                    "A": "Paragraph A",
                    "B": "Paragraph B",
                    "C": "Paragraph D",
                    "D": "Paragraph F"
                },
                "correct_option": "B",
                "explanation": "Đoạn B đề cập đến các thí nghiệm bác bỏ giả thuyết cũ cho rằng ngáp là phản xạ để bù đắp sự thiếu hụt oxy trong phổi/máu."
            },
            {
                "id": "r3_q4",
                "type": "MATCHING_FEATURES",
                "stem": "Which university conducted research demonstrating that autistic children are significantly less susceptible to contagious yawning?",
                "options": {
                    "A": "University of Albany",
                    "B": "University of Leeds",
                    "C": "University of London",
                    "D": "University of Cambridge"
                },
                "correct_option": "C",
                "explanation": "Đoạn E chỉ rõ: 'Another study, led by Atsushi Senju, a cognitive researcher at the University of London... Since autistics have difficulty feeling empathy, then they shouldn't be susceptible to contagious yawning.'"
            },
            {
                "id": "r3_q5",
                "type": "MATCHING_FEATURES",
                "stem": "Which university's study discovered that there is no gender difference in contagious yawning, but it correlates with empathy?",
                "options": {
                    "A": "University of Albany",
                    "B": "University of Leeds",
                    "C": "University of London",
                    "D": "Harvard University"
                },
                "correct_option": "B",
                "explanation": "Nghiên cứu của University of Leeds (Đoạn D) theo dõi phản xạ ngáp tự nhiên và xác nhận không có sự khác biệt giữa nam và nữ, nhưng tỉ lệ ngáp lây truyền cao hơn ở người có chỉ số đồng cảm cao."
            }
        ]
    }
]

os.makedirs('data', exist_ok=True)
with open('data/reading_bank.json', 'w', encoding='utf-8') as f:
    json.dump(reading_bank, f, ensure_ascii=False, indent=2)

print(f"Successfully generated reading_bank.json with {len(reading_bank)} passages!")
