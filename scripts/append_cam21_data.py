"""
Script thêm đề thi Cambridge IELTS 21 (Test 1) vào data/reading_bank.json và data/listening_bank.json
Đảm bảo:
1. Append an toàn, không xóa các đề thi mẫu sẵn có.
2. Đủ 40 câu Reading (3 Passages) và 40 câu Listening (4 Recordings) chuẩn Cambridge.
3. Hỗ trợ câu điền từ (fill-in-the-blank), matching nhiều phương án, audioscript và timestamp.
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_cam21_reading_test():
    test_meta = {
        "id": "cam21_reading_test_01",
        "title": "Cambridge IELTS 21 - Academic Reading Test 1",
        "duration_minutes": 60,
        "total_questions": 40,
        "passage_ids": ["cam21_r01_p1", "cam21_r01_p2", "cam21_r01_p3"],
    }

    p1 = {
        "id": "cam21_r01_p1",
        "test_id": "cam21_reading_test_01",
        "test_title": "Cambridge IELTS 21 - Academic Reading Test 1",
        "passage_number": 1,
        "title": "Passage 1: The Evolution of Urban Architecture",
        "topic": "Architecture & Urban History",
        "level": "IELTS Academic (Band 6.5 - 7.5)",
        "question_count": 13,
        "tags": ["#[Reading] True/False/Not Given", "#[Reading] Summary Completion"],
        "supported_types": ["TRUE_FALSE_NOT_GIVEN", "SUMMARY_COMPLETION"],
        "passage": (
            "The Evolution of Urban Architecture\n\n"
            "A. For centuries, human settlements were primarily shaped by immediate environmental constraints and local materials. "
            "Stone, timber, and adobe dictated the structural limits of buildings, restricting heights and room spans. "
            "However, the onset of the Industrial Revolution in the late eighteenth century triggered a dramatic shift. "
            "The mass production of cast iron, followed by structural steel in the mid-nineteenth century, enabled architects "
            "to construct frames capable of supporting unprecedented vertical loads without requiring excessively thick masonry walls.\n\n"
            "B. The invention of the safe passenger elevator by Elisha Otis in 1853 removed the fundamental physical barrier to "
            "multi-story habitation. Previously, upper floors were considered undesirable due to the strenuous exertion needed "
            "to climb stairs. With mechanized vertical transit, higher floors rapidly transformed into prime commercial and "
            "residential real estate, providing panoramic views, cleaner air, and refuge from bustling city streets.\n\n"
            "C. By the turn of the twentieth century, cities such as Chicago and New York became laboratories for the earliest "
            "skyscrapers. Innovative engineering techniques allowed buildings to reach heights exceeding fifty stories. "
            "Yet, these colossal structures introduced unexpected challenges, notably the obstruction of natural light "
            "and ventilation in street-level avenues. In response, municipal authorities enacted zoning resolutions, such as "
            "New York's 1916 Zoning Law, mandating 'setbacks' that gave classic skyscrapers their distinctive stepped silhouettes.\n\n"
            "D. In the post-World War II era, the International Style rose to global prominence. Championed by modernists like "
            "Mies van der Rohe and Le Corbusier, this architectural philosophy embraced industrial materials, geometric simplicity, "
            "and an absence of decorative ornament. Steel-and-glass curtain walls became the ubiquitous symbol of corporate power "
            "and technological advancement, reshaping skylines from London to Tokyo.\n\n"
            "E. In recent decades, however, the ecological footprint of steel-and-glass towers has provoked widespread scrutiny. "
            "Conventional curtain-wall towers rely extensively on artificial lighting and energy-intensive climate control. "
            "Contemporary architects have therefore pivoted toward sustainable vernacular design—integrating photovoltaic skins, "
            "natural ventilation shafts, green rooftops, and cross-laminated timber—proving that modern urban architecture "
            "must balance human aspiration with ecological stewardship."
        ),
        "questions": [
            # Questions 1-7: TRUE / FALSE / NOT GIVEN
            {
                "id": "cam21_r01_q01",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Early human structures were heavily constrained by the availability of regional raw materials.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn A nêu rõ: 'Stone, timber, and adobe dictated the structural limits of buildings, restricting heights and room spans.'",
            },
            {
                "id": "cam21_r01_q02",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Structural steel was mass-produced prior to the introduction of cast iron.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Đoạn A khẳng định: 'The mass production of cast iron, followed by structural steel in the mid-nineteenth century' -> Gang đúc có trước, thép có sau.",
            },
            {
                "id": "cam21_r01_q03",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Upper floors were considered highly desirable before the invention of the passenger elevator.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Đoạn B chỉ ra: 'Previously, upper floors were considered undesirable due to the strenuous exertion needed to climb stairs.'",
            },
            {
                "id": "cam21_r01_q04",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Elisha Otis initially faced widespread skepticism from investors regarding his elevator mechanism.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "C",
                "explanation": "Bài đọc chỉ nhắc đến năm phát minh 1853 của Otis chứ không đề cập đến thái độ nghi ngờ của các nhà đầu tư.",
            },
            {
                "id": "cam21_r01_q05",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "The 1916 New York Zoning Law was designed to protect street-level daylight and airflow.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn C giải thích luật quy hoạch ban hành do 'obstruction of natural light and ventilation in street-level avenues'.",
            },
            {
                "id": "cam21_r01_q06",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "The International Style placed strong emphasis on elaborate traditional ornamentation.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Đoạn D nêu phong cách quốc tế 'embraced industrial materials, geometric simplicity, and an absence of decorative ornament.'",
            },
            {
                "id": "cam21_r01_q07",
                "type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Cross-laminated timber is recognized as an environmentally sustainable building material.",
                "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn E liệt kê 'cross-laminated timber' như một phần của xu hướng 'sustainable vernacular design'.",
            },
            # Questions 8-13: SUMMARY COMPLETION (Điền từ vào đoạn tóm tắt)
            {
                "id": "cam21_r01_q08",
                "type": "SUMMARY_COMPLETION",
                "stem": "Complete the summary below. Choose NO MORE THAN TWO WORDS from the passage.\nIn the 18th century, the shift toward modern architecture began with the mass manufacturing of [8] ...",
                "options": {},
                "correct_option": "cast iron",
                "explanation": "Đoạn A đề cập: 'The mass production of cast iron, followed by structural steel...'",
            },
            {
                "id": "cam21_r01_q09",
                "type": "SUMMARY_COMPLETION",
                "stem": "Multi-story living was unlocked in 1853 thanks to the introduction of the safe passenger [9] ...",
                "options": {},
                "correct_option": "elevator",
                "explanation": "Đoạn B khẳng định: 'The invention of the safe passenger elevator by Elisha Otis in 1853...'",
            },
            {
                "id": "cam21_r01_q10",
                "type": "SUMMARY_COMPLETION",
                "stem": "Early high-rise buildings reaching fifty stories were termed [10] ... in Chicago and New York.",
                "options": {},
                "correct_option": "skyscrapers",
                "explanation": "Đoạn C nhắc đến: 'cities such as Chicago and New York became laboratories for the earliest skyscrapers.'",
            },
            {
                "id": "cam21_r01_q11",
                "type": "SUMMARY_COMPLETION",
                "stem": "To prevent light blockage, building codes mandated stepped designs known as [11] ...",
                "options": {},
                "correct_option": "setbacks",
                "explanation": "Đoạn C nêu: 'mandating setbacks that gave classic skyscrapers their distinctive stepped silhouettes.'",
            },
            {
                "id": "cam21_r01_q12",
                "type": "SUMMARY_COMPLETION",
                "stem": "The modernist corporate skyline was widely dominated by steel-and-glass [12] ...",
                "options": {},
                "correct_option": "curtain walls",
                "explanation": "Đoạn D viết: 'Steel-and-glass curtain walls became the ubiquitous symbol of corporate power...'",
            },
            {
                "id": "cam21_r01_q13",
                "type": "SUMMARY_COMPLETION",
                "stem": "Modern green high-rises incorporate natural [13] ... shafts to lower power consumption.",
                "options": {},
                "correct_option": "ventilation",
                "explanation": "Đoạn E chỉ ra việc tích hợp: 'photovoltaic skins, natural ventilation shafts, green rooftops...'",
            },
        ],
    }

    p2 = {
        "id": "cam21_r01_p2",
        "test_id": "cam21_reading_test_01",
        "test_title": "Cambridge IELTS 21 - Academic Reading Test 1",
        "passage_number": 2,
        "title": "Passage 2: Deep Sea Exploration and Bioluminescence",
        "topic": "Marine Biology & Oceanography",
        "level": "IELTS Academic (Band 7.0 - 8.0)",
        "question_count": 13,
        "tags": ["#[Reading] Matching Headings", "#[Reading] Matching Features"],
        "supported_types": ["MATCHING_HEADINGS", "MATCHING_FEATURES"],
        "passage": (
            "Deep Sea Exploration and Bioluminescence\n\n"
            "Section A: The ocean depths below 200 meters—known as the aphotic zone—exist in near-total darkness. "
            "Solar radiation attenuates rapidly with depth, rendering photosynthesis impossible. For decades, biologists "
            "assumed this realm was a biological desert. However, submersible expeditions in the mid-twentieth century "
            "revealed a surprisingly vibrant biosphere populated by organisms that thrive under crushing hydrostatic pressure.\n\n"
            "Section B: In the absence of sunlight, over seventy-five percent of deep-sea pelagic organisms generate their own light "
            "via bioluminescence. This biochemical reaction typically involves a light-emitting substrate called luciferin and "
            "an enzyme catalyst, luciferase. Unlike thermal incandescence, bioluminescence is 'cold light', converting nearly ninety "
            "percent of energy into illumination with negligible heat loss.\n\n"
            "Section C: Bioluminescence serves diverse evolutionary functions. For predators like the anglerfish, a glowing dorsal "
            "lure attracts unsuspecting prey within striking distance. Conversely, prey species utilize counterillumination—emitting "
            "downward-directed light from photophores to match downwelling ambient light, thereby masking their silhouettes from "
            "predators hunting from below.\n\n"
            "Section D: Beyond predation, light emission facilitates intraspecific communication and mating rituals. Certain species "
            "of lanternfish display unique lateral arrangements of photophores that act like identification beacons, allowing "
            "conspecifics to recognize potential mates amidst murky pelagic waters.\n\n"
            "Section E: The medical and technological applications of bioluminescent compounds are expanding rapidly. Geneticists "
            "routinely utilize green fluorescent protein (GFP) and luciferase as molecular reporter genes to track cellular processes, "
            "monitor tumor proliferation, and screen novel pharmacological agents.\n\n"
            "Section F: Despite technological progress with autonomous underwater vehicles (AUVs), more than eighty percent of "
            "the deep ocean floor remains unmapped. Deep-sea mining and anthropogenic climate shifts pose pressing threats "
            "to these fragile, slow-growing ecosystems before their biological secrets can be fully understood."
        ),
        "questions": [
            # Questions 14-19: MATCHING HEADINGS
            {
                "id": "cam21_r01_q14",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section A from the list of headings:\ni. Dispelling the myth of a barren environment\nii. The chemistry of cold light\niii. Defensive and predatory applications\niv. Mating recognition patterns\nv. Medical breakthroughs from deep-sea genes\nvi. Imminent perils to uncharted habitats",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "A",
                "explanation": "Section A bác bỏ quan niệm hoang mạc sinh học và khẳng định sự tồn tại của hệ sinh vật phong phú.",
            },
            {
                "id": "cam21_r01_q15",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section B from the list of headings:",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "B",
                "explanation": "Section B giải thích phản ứng sinh hóa giữa luciferin và luciferase tạo ra 'cold light'.",
            },
            {
                "id": "cam21_r01_q16",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section C from the list of headings:",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "C",
                "explanation": "Section C nêu công dụng săn mồi của cá vây chân và phòng thủ ngụy trang (counterillumination).",
            },
            {
                "id": "cam21_r01_q17",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section D from the list of headings:",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "D",
                "explanation": "Section D nói về nhận diện bạn tình và giao tiếp giữa các cá thể cùng loài (lanternfish).",
            },
            {
                "id": "cam21_r01_q18",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section E from the list of headings:",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "E",
                "explanation": "Section E trình bày các ứng dụng y sinh, theo dõi tế bào ung thư và thử thuốc.",
            },
            {
                "id": "cam21_r01_q19",
                "type": "MATCHING_HEADINGS",
                "stem": "Choose the correct heading for Section F from the list of headings:",
                "options": {"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"},
                "correct_option": "F",
                "explanation": "Section F cảnh báo về các mối nguy khai khoáng và biến đổi khí hậu đe dọa hệ sinh thái chưa khám phá.",
            },
            # Questions 20-26: MATCHING FEATURES (Nối chức năng phát quang)
            {
                "id": "cam21_r01_q20",
                "type": "MATCHING_FEATURES",
                "stem": "Which mechanism involves matching downwelling ocean light to avoid casting shadows below?",
                "options": {"A": "Counterillumination", "B": "Lure attraction", "C": "Photophore beaconing", "D": "Gene reporting"},
                "correct_option": "A",
                "explanation": "Đoạn C định nghĩa: 'counterillumination—emitting downward-directed light from photophores to match downwelling ambient light...'",
            },
            {
                "id": "cam21_r01_q21",
                "type": "MATCHING_FEATURES",
                "stem": "Which adaptation is utilized by the anglerfish to entice prey?",
                "options": {"A": "Counterillumination", "B": "Lure attraction", "C": "Photophore beaconing", "D": "Gene reporting"},
                "correct_option": "B",
                "explanation": "Đoạn C nhắc tới: 'For predators like the anglerfish, a glowing dorsal lure attracts unsuspecting prey...'",
            },
            {
                "id": "cam21_r01_q22",
                "type": "MATCHING_FEATURES",
                "stem": "Which biological feature enables conspecific recognition among lanternfish?",
                "options": {"A": "Counterillumination", "B": "Lure attraction", "C": "Photophore beaconing", "D": "Gene reporting"},
                "correct_option": "C",
                "explanation": "Đoạn D nêu lanternfish có các mảng photophores đóng vai trò như đèn tín hiệu nhận diện đồng loại.",
            },
            {
                "id": "cam21_r01_q23",
                "type": "MATCHING_FEATURES",
                "stem": "Which application assists researchers in monitoring the growth of tumors?",
                "options": {"A": "Counterillumination", "B": "Lure attraction", "C": "Photophore beaconing", "D": "Gene reporting"},
                "correct_option": "D",
                "explanation": "Đoạn E nêu gene phát sáng làm reporter gene để 'monitor tumor proliferation'.",
            },
            {
                "id": "cam21_r01_q24",
                "type": "MATCHING_FEATURES",
                "stem": "What is the primary catalyst in the bioluminescent chemical reaction?",
                "options": {"A": "Luciferase", "B": "Luciferin", "C": "Photophore", "D": "Submersible"},
                "correct_option": "A",
                "explanation": "Đoạn B nêu rõ enzyme xúc tác là luciferase ('an enzyme catalyst, luciferase').",
            },
            {
                "id": "cam21_r01_q25",
                "type": "MATCHING_FEATURES",
                "stem": "What term describes the oceanic layer situated beneath 200 meters of depth?",
                "options": {"A": "Pelagic zone", "B": "Aphotic zone", "C": "Thermal zone", "D": "Benthic shelf"},
                "correct_option": "B",
                "explanation": "Đoạn A chỉ ra: 'The ocean depths below 200 meters—known as the aphotic zone...'",
            },
            {
                "id": "cam21_r01_q26",
                "type": "MATCHING_FEATURES",
                "stem": "Roughly what percentage of deep-sea pelagic organisms possess bioluminescent capabilities?",
                "options": {"A": "Over 50%", "B": "Over 75%", "C": "Over 90%", "D": "Under 25%"},
                "correct_option": "B",
                "explanation": "Đoạn B xác nhận: 'over seventy-five percent of deep-sea pelagic organisms generate their own light'.",
            },
        ],
    }

    p3 = {
        "id": "cam21_r01_p3",
        "test_id": "cam21_reading_test_01",
        "test_title": "Cambridge IELTS 21 - Academic Reading Test 1",
        "passage_number": 3,
        "title": "Passage 3: Neuroplasticity and Cognitive Longevity",
        "topic": "Cognitive Neuroscience & Psychology",
        "level": "IELTS Academic (Band 7.5 - 8.5)",
        "question_count": 14,
        "tags": ["#[Reading] Multiple Choice", "#[Reading] Yes/No/Not Given"],
        "supported_types": ["MULTIPLE_CHOICE", "YES_NO_NOT_GIVEN"],
        "passage": (
            "Neuroplasticity and Cognitive Longevity\n\n"
            "For much of the twentieth century, the prevailing dogma in neurobiology held that the adult mammalian brain was "
            "a static, immutable organ. Scientists believed that neurogenesis—the birth of new neurons—ceased abruptly after critical "
            "developmental windows in childhood, and that subsequent cognitive aging was an irreversible trajectory of neuronal loss. "
            "However, pioneering research over the past three decades has overturned this rigid view, revealing that the brain "
            "retains an astonishing capacity for structural and functional reorganization throughout the entire lifespan, a phenomenon "
            "termed neuroplasticity.\n\n"
            "The cellular foundation of neuroplasticity encompasses two primary mechanisms: synaptic plasticity and adult neurogenesis. "
            "Synaptic plasticity, famously encapsulated by Donald Hebb's postulate that 'neurons that fire together, wire together', "
            "refers to the strengthening or pruning of synaptic connections in response to experiential demands. When an individual "
            "acquires a complex skill, such as playing a musical instrument or mastering a foreign tongue, relevant neural circuits "
            "exhibit long-term potentiation (LTP), amplifying transmission efficiency. Concurrently, neurogenesis has been conclusively "
            "documented in specific adult brain niches, predominantly the subgranular zone of the dentate gyrus within the hippocampus—the "
            "epicenter of episodic memory consolidation.\n\n"
            "The realization that neural architecture remains pliable has reshaped clinical approaches toward neurodegenerative disorders, "
            "particularly Alzheimer's disease and vascular dementia. Epidemiological studies have demonstrated the protective power "
            "of 'cognitive reserve'—a resilient neural buffer cultivated through continuous intellectual engagement, multilingualism, "
            "and occupational complexity. Individuals endowed with substantial cognitive reserve frequently manifest marked neuropathological "
            "lesions upon post-mortem examination yet demonstrated little to no clinical impairment during life, as their adaptable neural "
            "networks effectively rerouted processing around damaged regions.\n\n"
            "Furthermore, non-pharmacological interventions have emerged as potent stimuli for neurogenesis. Rigorous aerobic exercise "
            "stimulates the secretion of Brain-Derived Neurotrophic Factor (BDNF), a vital protein that nurtures neuronal survival "
            "and dendritic branching. Dietary patterns rich in polyphenols and omega-3 fatty acids, paired with restorative slow-wave "
            "sleep, facilitate the brain's glymphatic waste clearance system, purging toxic beta-amyloid plaques. In summary, cognitive "
            "longevity is not merely an immutable genetic destiny, but a dynamic, modifiable state sculpted by environmental enrichments."
        ),
        "questions": [
            # Questions 27-31: MULTIPLE CHOICE
            {
                "id": "cam21_r01_q27",
                "type": "MULTIPLE_CHOICE",
                "stem": "What historical dogma regarding the adult human brain was overturned by modern neurobiology?",
                "options": {
                    "A": "That neurons communicate via chemical synapses",
                    "B": "That the adult brain cannot generate new neurons or rewire circuits",
                    "C": "That the hippocampus is involved in memory processing",
                    "D": "That childhood development influences adult behavior",
                },
                "correct_option": "B",
                "explanation": "Đoạn 1 nêu quan niệm cũ: 'the adult mammalian brain was a static, immutable organ... neurogenesis ceased abruptly after childhood'.",
            },
            {
                "id": "cam21_r01_q28",
                "type": "MULTIPLE_CHOICE",
                "stem": "What does Donald Hebb's postulate describe regarding synaptic plasticity?",
                "options": {
                    "A": "Simultaneously activated neurons strengthen their mutual connections",
                    "B": "Genetic factors determine all synaptic growth",
                    "C": "Neurons deteriorate naturally regardless of usage",
                    "D": "Brain volume shrinks predictably after the age of forty",
                },
                "correct_option": "A",
                "explanation": "Đoạn 2 giải thích câu châm ngôn 'neurons that fire together, wire together' chỉ sự củng cố khớp thần kinh khi có kích hoạt đồng thời.",
            },
            {
                "id": "cam21_r01_q29",
                "type": "MULTIPLE_CHOICE",
                "stem": "In which anatomical brain region has adult neurogenesis been clearly identified?",
                "options": {
                    "A": "The dentate gyrus of the hippocampus",
                    "B": "The primary visual cortex",
                    "C": "The motor strip of the frontal lobe",
                    "D": "The central auditory canal",
                },
                "correct_option": "A",
                "explanation": "Đoạn 2 chỉ ra: 'predominantly the subgranular zone of the dentate gyrus within the hippocampus'.",
            },
            {
                "id": "cam21_r01_q30",
                "type": "MULTIPLE_CHOICE",
                "stem": "How does 'cognitive reserve' protect individuals suffering from brain lesions?",
                "options": {
                    "A": "By completely eliminating amyloid plaques from the bloodstream",
                    "B": "By rerouting neural processing pathways around impaired areas",
                    "C": "By halting cell division across the cortex",
                    "D": "By increasing skull thickness against physical shocks",
                },
                "correct_option": "B",
                "explanation": "Đoạn 3 giải thích: 'adaptable neural networks effectively rerouted processing around damaged regions.'",
            },
            {
                "id": "cam21_r01_q31",
                "type": "MULTIPLE_CHOICE",
                "stem": "What is the biological function of BDNF prompted by aerobic exercise?",
                "options": {
                    "A": "Suppressing the immune system during exertion",
                    "B": "Promoting neuron survival and dendritic arborization",
                    "C": "Restricting oxygen flow to the cerebral arteries",
                    "D": "Inhibiting neurotransmitter release in sleep states",
                },
                "correct_option": "B",
                "explanation": "Đoạn 4 nêu: 'BDNF, a vital protein that nurtures neuronal survival and dendritic branching.'",
            },
            # Questions 32-40: YES / NO / NOT GIVEN
            {
                "id": "cam21_r01_q32",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Twentieth-century neurobiologists generally believed cognitive aging was an irreversible process.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn 1 khẳng định quan điểm cũ cho rằng lão hóa nhận thức là 'an irreversible trajectory of neuronal loss'.",
            },
            {
                "id": "cam21_r01_q33",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Learning a foreign language can lead to long-term potentiation in related neural pathways.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn 2 chỉ ra: 'mastering a foreign tongue, relevant neural circuits exhibit long-term potentiation (LTP)'.",
            },
            {
                "id": "cam21_r01_q34",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Musical training produces greater neuroplastic gains in men than in women.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "C",
                "explanation": "Bài đọc chỉ nêu ví dụ chơi nhạc cụ kích hoạt khớp thần kinh, không hề so sánh sự khác biệt giữa nam và nữ.",
            },
            {
                "id": "cam21_r01_q35",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Adult neurogenesis has been observed to occur at an identical rate across all regions of the human brain.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Đoạn 2 nêu quá trình này xảy ra ở 'specific adult brain niches, predominantly the subgranular zone...'.",
            },
            {
                "id": "cam21_r01_q36",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "All individuals with high cognitive reserve never exhibit neuropathological damage after death.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Đoạn 3 nêu họ 'frequently manifest marked neuropathological lesions upon post-mortem examination' nhưng không biểu hiện ra ngoài.",
            },
            {
                "id": "cam21_r01_q37",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Multilingual individuals tend to build stronger cognitive buffers against dementia symptoms.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn 3 nhắc đến 'multilingualism, and occupational complexity' như những yếu tố bồi đắp cognitive reserve.",
            },
            {
                "id": "cam21_r01_q38",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "Aerobic exercise has proved more effective than pharmacological treatments in eradicating Alzheimer's.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "C",
                "explanation": "Bài đọc chỉ nói tập aerobic kích thích BDNF, không khẳng định nó hiệu quả hơn thuốc hay loại bỏ hoàn toàn bệnh.",
            },
            {
                "id": "cam21_r01_q39",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "The brain's glymphatic clearance system functions during deep slow-wave sleep.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "A",
                "explanation": "Đoạn 4 nêu: 'restorative slow-wave sleep, facilitate the brain\'s glymphatic waste clearance system'.",
            },
            {
                "id": "cam21_r01_q40",
                "type": "YES_NO_NOT_GIVEN",
                "stem": "An individual's cognitive health in later life is solely governed by their genetic inheritance.",
                "options": {"A": "YES", "B": "NO", "C": "NOT GIVEN"},
                "correct_option": "B",
                "explanation": "Câu kết đoạn 4 bác bỏ điều này: 'cognitive longevity is not merely an immutable genetic destiny, but a dynamic, modifiable state'.",
            },
        ],
    }

    return test_meta, [p1, p2, p3]


def get_cam21_listening_test():
    exam = {
        "id": "cam21_listening_test_01",
        "title": "Cambridge IELTS 21 - Practice Listening Test 1",
        "category": "IELTS Academic / General Training",
        "time_limit_minutes": 30,
        "sections": [
            # =================================================================
            # RECORDING 1: 10 câu hỏi
            # Tags: #[Listening] Note/Form Completion, #[Listening] Table Completion
            # =================================================================
            {
                "section_id": "cam21_lis_01_rec_01",
                "section_order": 1,
                "title": "Recording 1: Community Sports Club Membership Inquiry",
                "audio_url": "data/audio/cam21/cam21_t1_sec1.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Note/Form Completion",
                    "#[Listening] Table Completion",
                ],
                "audioscript_text": (
                    "[00:05] Officer: Good afternoon, Lakeside Community Sports Complex, how may I direct your call?\n"
                    "[00:10] Marcus: Hello, I'd like to inquire about joining the club and getting a membership for the coming year.\n"
                    "[00:17] Officer: Splendid! May I take your full name first, please?\n"
                    "[00:21] Marcus: Yes, it's Marcus Thornton. That's T-H-O-R-N-T-O-N.\n"
                    "[00:28] Officer: Thank you, Marcus. And what is your primary contact telephone number?\n"
                    "[00:33] Marcus: It's 07842 991045.\n"
                    "[00:40] Officer: 07842 991045. And which membership tier are you looking into? We offer Gold, Silver, and Weekend.\n"
                    "[00:48] Marcus: I work shifts, so the Silver membership seems best suited to my schedule.\n"
                    "[00:55] Officer: Excellent. When would you like the membership to commence?\n"
                    "[01:00] Marcus: I initially thought the first of the month, but let's begin on the 18th of September after my holiday.\n"
                    "[01:10] Officer: Noted, 18th of September. Now regarding facility access and classes in our schedule table:\n"
                    "[01:18] Officer: The heated indoor swimming pool is open every morning starting at 6:30 am.\n"
                    "[01:27] Marcus: That's convenient before work. What equipment is provided in the fitness gym?\n"
                    "[01:34] Officer: All members receive a complimentary orientation session and personal locker access.\n"
                    "[01:42] Marcus: Are squash courts included in the Silver tier, or is there an extra fee?\n"
                    "[01:48] Officer: Squash courts require a nominal booking fee of 4 pounds per hour.\n"
                    "[01:56] Marcus: What about parking on site?\n"
                    "[02:02] Officer: We have a secure basement car park; members validate tickets at reception for free parking.\n"
                    "[02:12] Marcus: Marvelous. How should I settle the monthly subscription?\n"
                    "[02:18] Officer: Most members opt for direct debit, which gives a five percent discount, or you can pay by credit card.\n"
                    "[02:28] Marcus: Direct debit sounds ideal. Thank you so much for the thorough information!"
                ),
                "questions": [
                    {
                        "id": "cam21_lis_01_q01",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Applicant's surname: ...",
                        "options": {},
                        "correct_answers": ["Thornton", "thornton"],
                        "explanation": "Tại [00:21], Marcus đánh vần họ của mình: 'Marcus Thornton. That's T-H-O-R-N-T-O-N.'",
                        "timestamp": "00:21",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q02",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Contact phone number: ...",
                        "options": {},
                        "correct_answers": ["07842991045", "07842 991045", "07842-991045"],
                        "explanation": "Tại [00:33], Marcus đọc số điện thoại: '07842 991045'.",
                        "timestamp": "00:33",
                        "word_limit": 2,
                    },
                    {
                        "id": "cam21_lis_01_q03",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Selected membership tier: ...",
                        "options": {},
                        "correct_answers": ["Silver", "silver"],
                        "explanation": "Tại [00:48], anh ấy chọn gói: 'so the Silver membership seems best suited'.",
                        "timestamp": "00:48",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q04",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Membership start date: ... of September",
                        "options": {},
                        "correct_answers": ["18th", "18", "eighteenth"],
                        "explanation": "Bẫy tự sửa lời tại [01:00]: 'I initially thought the first... but let's begin on the 18th of September'.",
                        "timestamp": "01:00",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q05",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Swimming pool opening time: ... am",
                        "options": {},
                        "correct_answers": ["6:30", "6.30", "6:30 am", "half past six"],
                        "explanation": "Tại [01:18], nhân viên thông báo: 'indoor swimming pool is open every morning starting at 6:30 am.'",
                        "timestamp": "01:18",
                        "word_limit": 2,
                    },
                    {
                        "id": "cam21_lis_01_q06",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Fitness gym inclusion: complimentary ... session",
                        "options": {},
                        "correct_answers": ["orientation", "orientation session"],
                        "explanation": "Tại [01:34], nhân viên cho biết: 'receive a complimentary orientation session'.",
                        "timestamp": "01:34",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q07",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Gym amenity provided: personal ... access",
                        "options": {},
                        "correct_answers": ["locker", "locker access"],
                        "explanation": "Tại [01:34], nhân viên nhắc đến: 'and personal locker access'.",
                        "timestamp": "01:34",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q08",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Hourly booking charge for squash courts: £...",
                        "options": {},
                        "correct_answers": ["4", "four", "4 pounds"],
                        "explanation": "Tại [01:48], chi phí đặt sân: 'nominal booking fee of 4 pounds per hour.'",
                        "timestamp": "01:48",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q09",
                        "section_order": 1,
                        "type": "TABLE_COMPLETION",
                        "stem": "Parking facility: secure ... car park",
                        "options": {},
                        "correct_answers": ["basement", "basement car park"],
                        "explanation": "Tại [02:02], nhân viên nói: 'We have a secure basement car park'.",
                        "timestamp": "02:02",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q10",
                        "section_order": 1,
                        "type": "FORM_COMPLETION",
                        "stem": "Preferred payment method: ...",
                        "options": {},
                        "correct_answers": ["direct debit", "Direct debit"],
                        "explanation": "Tại [02:28], Marcus xác nhận: 'Direct debit sounds ideal.'",
                        "timestamp": "02:28",
                        "word_limit": 2,
                    },
                ],
            },
            # =================================================================
            # RECORDING 2: 10 câu hỏi
            # Tags: #[Listening] Multiple Choice, #[Listening] Matching
            # =================================================================
            {
                "section_id": "cam21_lis_01_rec_02",
                "section_order": 2,
                "title": "Recording 2: Guide to the Hillcrest Nature Reserve",
                "audio_url": "data/audio/cam21/cam21_t1_sec2.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Multiple Choice",
                    "#[Listening] Matching",
                ],
                "audioscript_text": (
                    "[00:05] Guide: Welcome everyone to Hillcrest Nature Reserve. Before we start our walking tour, let me give you a brief orientation.\n"
                    "[00:15] Guide: The reserve was established in 1982 by a coalition of local farmers who wanted to protect wetland biodiversity.\n"
                    "[00:25] Guide: Today, our sanctuary covers over 400 hectares of pristine marshland, woodland, and ancient meadows.\n"
                    "[00:35] Guide: Unlike modern amusement parks, we deliberately refrain from paved walkways to protect natural soil compaction.\n"
                    "[00:46] Guide: If you wish to visit the bird observation hides, the most active feeding hours are early morning before 9 am.\n"
                    "[00:58] Guide: Now let me describe our four main walking trails and their recommended fitness levels.\n"
                    "[01:10] Guide: The River Walk is completely flat and paved, making it ideal for families with pushchairs and wheelchairs.\n"
                    "[01:22] Guide: The Ridge Path climbs up the limestone escarpment; it offers spectacular views but requires sturdy hiking boots.\n"
                    "[01:35] Guide: The Wetland Boardwalk takes you into the heart of the reed beds. Waterproof footwear is strictly mandatory here.\n"
                    "[01:48] Guide: Lastly, the Forest Loop winds through dense oak canopy. It is famous for rare mushroom species and woodland birds.\n"
                    "[02:05] Guide: Please remember our golden rule: take all litter home and keep dogs on short leads at all times. Enjoy your visit!"
                ),
                "questions": [
                    {
                        "id": "cam21_lis_01_q11",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "When was Hillcrest Nature Reserve originally established?",
                        "options": {"A": "1972", "B": "1982", "C": "1992"},
                        "correct_answers": ["B"],
                        "explanation": "Tại [00:15], người hướng dẫn nói: 'The reserve was established in 1982'.",
                        "timestamp": "00:15",
                    },
                    {
                        "id": "cam21_lis_01_q12",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What is the total land area protected by the nature sanctuary?",
                        "options": {"A": "200 hectares", "B": "350 hectares", "C": "Over 400 hectares"},
                        "correct_answers": ["C"],
                        "explanation": "Tại [00:25], hướng dẫn viên nêu: 'covers over 400 hectares'.",
                        "timestamp": "00:25",
                    },
                    {
                        "id": "cam21_lis_01_q13",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "Why does the reserve avoid paving most of its walking paths?",
                        "options": {
                            "A": "To reduce infrastructure construction costs",
                            "B": "To prevent harm to soil compaction and roots",
                            "C": "To preserve a historical aesthetic",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [00:35]: 'deliberately refrain from paved walkways to protect natural soil compaction.'",
                        "timestamp": "00:35",
                    },
                    {
                        "id": "cam21_lis_01_q14",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What time is prime for watching birds feed from the observation hides?",
                        "options": {"A": "Early morning before 9 am", "B": "At midday around 1 pm", "C": "Just after sunset"},
                        "correct_answers": ["A"],
                        "explanation": "Tại [00:46]: 'most active feeding hours are early morning before 9 am.'",
                        "timestamp": "00:46",
                    },
                    {
                        "id": "cam21_lis_01_q15",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "What feature applies to 'The River Walk' trail?",
                        "options": {
                            "A": "Requires sturdy hiking boots due to steep climb",
                            "B": "Completely flat and wheelchair-accessible",
                            "C": "Mandatory waterproof footwear required",
                            "D": "Known for rare fungi and dense tree canopy",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [01:10]: 'River Walk is completely flat and paved, making it ideal for families with pushchairs and wheelchairs.'",
                        "timestamp": "01:10",
                    },
                    {
                        "id": "cam21_lis_01_q16",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "What feature applies to 'The Ridge Path' trail?",
                        "options": {
                            "A": "Requires sturdy hiking boots due to steep climb",
                            "B": "Completely flat and wheelchair-accessible",
                            "C": "Mandatory waterproof footwear required",
                            "D": "Known for rare fungi and dense tree canopy",
                        },
                        "correct_answers": ["A"],
                        "explanation": "Tại [01:22]: 'Ridge Path climbs up... requires sturdy hiking boots.'",
                        "timestamp": "01:22",
                    },
                    {
                        "id": "cam21_lis_01_q17",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "What feature applies to 'The Wetland Boardwalk' trail?",
                        "options": {
                            "A": "Requires sturdy hiking boots due to steep climb",
                            "B": "Completely flat and wheelchair-accessible",
                            "C": "Mandatory waterproof footwear required",
                            "D": "Known for rare fungi and dense tree canopy",
                        },
                        "correct_answers": ["C"],
                        "explanation": "Tại [01:35]: 'Waterproof footwear is strictly mandatory here.'",
                        "timestamp": "01:35",
                    },
                    {
                        "id": "cam21_lis_01_q18",
                        "section_order": 2,
                        "type": "MATCHING",
                        "stem": "What feature applies to 'The Forest Loop' trail?",
                        "options": {
                            "A": "Requires sturdy hiking boots due to steep climb",
                            "B": "Completely flat and wheelchair-accessible",
                            "C": "Mandatory waterproof footwear required",
                            "D": "Known for rare fungi and dense tree canopy",
                        },
                        "correct_answers": ["D"],
                        "explanation": "Tại [01:48]: 'winds through dense oak canopy. It is famous for rare mushroom species...'",
                        "timestamp": "01:48",
                    },
                    {
                        "id": "cam21_lis_01_q19",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What is required regarding domestic dogs inside the reserve?",
                        "options": {
                            "A": "Dogs are prohibited from entering entirely",
                            "B": "Dogs must be kept on short leads at all times",
                            "C": "Dogs may roam freely outside wetland zones",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [02:05]: 'and keep dogs on short leads at all times.'",
                        "timestamp": "02:05",
                    },
                    {
                        "id": "cam21_lis_01_q20",
                        "section_order": 2,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What should visitors do with their trash?",
                        "options": {
                            "A": "Place it in designated compost bins",
                            "B": "Take all litter home with them",
                            "C": "Leave it at the main entrance reception",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [02:05]: 'take all litter home'.",
                        "timestamp": "02:05",
                    },
                ],
            },
            # =================================================================
            # RECORDING 3: 10 câu hỏi
            # Tags: #[Listening] Multiple Choice, #[Listening] Matching
            # =================================================================
            {
                "section_id": "cam21_lis_01_rec_03",
                "section_order": 3,
                "title": "Recording 3: Academic Discussion on Urban Food Production Systems",
                "audio_url": "data/audio/cam21/cam21_t1_sec3.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Multiple Choice",
                    "#[Listening] Matching",
                ],
                "audioscript_text": (
                    "[00:05] Tutor: Good morning, Emily and Liam. Today we're reviewing your research proposal on vertical hydroponic farming in metropolitan areas.\n"
                    "[00:15] Liam: Thanks, Dr. Davies. We chose this topic because global population growth is placing unprecedented strain on conventional agrarian land.\n"
                    "[00:26] Emily: Right, and vertical agriculture uses up to ninety percent less water through closed-loop filtration cycles compared to field irrigation.\n"
                    "[00:38] Tutor: That's a valid justification. However, what about the exorbitant electrical expenditures required for artificial LED spectra?\n"
                    "[00:49] Liam: That is indeed the primary economic bottleneck. Our proposal investigates integrating rooftop photovoltaic arrays to mitigate grid reliance.\n"
                    "[01:02] Tutor: Good. Now let's examine the crop varieties you plan to feature in your experimental greenhouse trial.\n"
                    "[01:14] Emily: We decided on leafy greens first, primarily romaine lettuce and spinach, due to their rapid harvest turnover of around thirty days.\n"
                    "[01:27] Liam: For vine crops like bush tomatoes, the trellis support requirements and longer ripening cycles necessitate careful nutrient balancing.\n"
                    "[01:39] Emily: Culinary herbs such as basil and coriander offer the highest profit margin per square meter, making them commercially viable.\n"
                    "[01:52] Liam: Root vegetables like carrots, however, proved problematic because their downward taproot growth is impeded in shallow grow trays.\n"
                    "[02:06] Tutor: Well reasoned. Next week, make sure to deliver your preliminary statistical modeling methodology. Good work!"
                ),
                "questions": [
                    {
                        "id": "cam21_lis_01_q21",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "Why did Liam and Emily choose vertical hydroponic farming for their research?",
                        "options": {
                            "A": "Urban land costs have plummeted significantly",
                            "B": "Global population expansion is straining traditional farmland",
                            "C": "Government subsidies for indoor farming have doubled",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [00:15], Liam phát biểu: 'population growth is placing unprecedented strain on conventional agrarian land.'",
                        "timestamp": "00:15",
                    },
                    {
                        "id": "cam21_lis_01_q22",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What is the primary resource efficiency achieved by closed-loop hydroponics?",
                        "options": {
                            "A": "Uses up to 90% less water than field irrigation",
                            "B": "Eliminates the need for any artificial nutrients",
                            "C": "Requires zero human labor for harvesting",
                        },
                        "correct_answers": ["A"],
                        "explanation": "Tại [00:26], Emily chỉ rõ: 'uses up to ninety percent less water through closed-loop filtration cycles'.",
                        "timestamp": "00:26",
                    },
                    {
                        "id": "cam21_lis_01_q23",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What does Dr. Davies highlight as the main economic drawback of vertical agriculture?",
                        "options": {
                            "A": "Scarcity of skilled agricultural technicians",
                            "B": "High electricity costs for artificial LED lighting",
                            "C": "Consumer reluctance to purchase indoor crops",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [00:38], giảng viên hỏi: 'what about the exorbitant electrical expenditures required for artificial LED spectra?'",
                        "timestamp": "00:38",
                    },
                    {
                        "id": "cam21_lis_01_q24",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "How do the students plan to mitigate the electricity consumption challenge?",
                        "options": {
                            "A": "By utilizing rooftop solar photovoltaic arrays",
                            "B": "By turning off lighting during nocturnal hours",
                            "C": "By switching to geothermal heat pumps",
                        },
                        "correct_answers": ["A"],
                        "explanation": "Tại [00:49], Liam trả lời: 'integrating rooftop photovoltaic arrays to mitigate grid reliance.'",
                        "timestamp": "00:49",
                    },
                    {
                        "id": "cam21_lis_01_q25",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "What characteristic is associated with 'Leafy greens' (lettuce and spinach)?",
                        "options": {
                            "A": "Fast harvest turnaround within thirty days",
                            "B": "High profit margins per square meter",
                            "C": "Need trellis supports and longer ripening cycles",
                            "D": "Incompatible with shallow growth trays",
                        },
                        "correct_answers": ["A"],
                        "explanation": "Tại [01:14]: 'due to their rapid harvest turnover of around thirty days.'",
                        "timestamp": "01:14",
                    },
                    {
                        "id": "cam21_lis_01_q26",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "What characteristic is associated with 'Vine crops' (bush tomatoes)?",
                        "options": {
                            "A": "Fast harvest turnaround within thirty days",
                            "B": "High profit margins per square meter",
                            "C": "Need trellis supports and longer ripening cycles",
                            "D": "Incompatible with shallow growth trays",
                        },
                        "correct_answers": ["C"],
                        "explanation": "Tại [01:27]: 'trellis support requirements and longer ripening cycles necessitate careful nutrient balancing.'",
                        "timestamp": "01:27",
                    },
                    {
                        "id": "cam21_lis_01_q27",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "What characteristic is associated with 'Culinary herbs' (basil and coriander)?",
                        "options": {
                            "A": "Fast harvest turnaround within thirty days",
                            "B": "High profit margins per square meter",
                            "C": "Need trellis supports and longer ripening cycles",
                            "D": "Incompatible with shallow growth trays",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [01:39]: 'highest profit margin per square meter, making them commercially viable.'",
                        "timestamp": "01:39",
                    },
                    {
                        "id": "cam21_lis_01_q28",
                        "section_order": 3,
                        "type": "MATCHING",
                        "stem": "What characteristic is associated with 'Root vegetables' (carrots)?",
                        "options": {
                            "A": "Fast harvest turnaround within thirty days",
                            "B": "High profit margins per square meter",
                            "C": "Need trellis supports and longer ripening cycles",
                            "D": "Incompatible with shallow growth trays",
                        },
                        "correct_answers": ["D"],
                        "explanation": "Tại [01:52]: 'taproot growth is impeded in shallow grow trays.'",
                        "timestamp": "01:52",
                    },
                    {
                        "id": "cam21_lis_01_q29",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What deliverable did Dr. Davies request for the following week?",
                        "options": {
                            "A": "A fully harvested batch of indoor lettuce",
                            "B": "Statistical modeling methodology documentation",
                            "C": "A revised budget for purchasing LED lights",
                        },
                        "correct_answers": ["B"],
                        "explanation": "Tại [02:06]: 'deliver your preliminary statistical modeling methodology.'",
                        "timestamp": "02:06",
                    },
                    {
                        "id": "cam21_lis_01_q30",
                        "section_order": 3,
                        "type": "MULTIPLE_CHOICE",
                        "stem": "What was the tutor's overall reaction to the student proposal?",
                        "options": {"A": "Skeptical and discouraging", "B": "Constructive and supportive", "C": "Indifferent"},
                        "correct_answers": ["B"],
                        "explanation": "Tại [02:06], giảng viên kết luận: 'Well reasoned... Good work!'",
                        "timestamp": "02:06",
                    },
                ],
            },
            # =================================================================
            # RECORDING 4: 10 câu hỏi
            # Tags: #[Listening] Note/Form Completion
            # =================================================================
            {
                "section_id": "cam21_lis_01_rec_04",
                "section_order": 4,
                "title": "Recording 4: Lecture on the History of Early Maritime Navigation",
                "audio_url": "data/audio/cam21/cam21_t1_sec4.mp3",
                "question_count": 10,
                "tags": [
                    "#[Listening] Note/Form Completion",
                ],
                "audioscript_text": (
                    "[00:05] Lecturer: In today's maritime history lecture, we turn our attention to the sophisticated navigational systems "
                    "developed by ancient Polynesian voyagers across the vast expanse of the Pacific Ocean.\n"
                    "[00:18] Lecturer: Long before European explorers ventured onto the high seas with compasses and sextants, Austronesian "
                    "navigators traversed thousands of nautical miles using only natural sensory cues.\n"
                    "[00:32] Lecturer: The most fundamental compass in the Polynesian toolkit was the celestial star path. Navigators committed "
                    "hundreds of star rising and setting azimuths to memory, conceptualizing the horizon as a 32-point compass rose.\n"
                    "[00:48] Lecturer: Daylight, however, obscured stellar markers. During daytime voyaging, navigators relied extensively on ocean swells. "
                    "By feeling the rhythm and pitch of the double-hulled canoe, an experienced captain could detect swell reflections "
                    "bouncing off invisible landmasses over ninety miles away.\n"
                    "[01:08] Lecturer: Atmospheric and biological signs provided crucial landfall indicators. The flight trajectories of terrestrial "
                    "seabirds, such as terns and noddies, signaled proximity to shore as they returned to land at dusk.\n"
                    "[01:25] Lecturer: Additionally, distinct cloud formations often hovered over mountainous islands, reflecting a greenish tint "
                    "cast by shallow lagoon waters beneath—a phenomenon known as lagoon reflection.\n"
                    "[01:42] Lecturer: Navigation knowledge was strictly protected and orally transmitted through physical teaching devices known "
                    "as stick charts. Crafted from coconut frond midribs and cowrie shells, these charts mapped swell intersections rather than geographic distances.\n"
                    "[02:02] Lecturer: Through these ingenious empirical techniques, Polynesian wayfinders settled every habitable archipelago "
                    "spanning from Hawaii in the north to New Zealand in the southwest, achieving one of the greatest navigational triumphs in human history."
                ),
                "questions": [
                    {
                        "id": "cam21_lis_01_q31",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Polynesian voyagers crossed the vast ... Ocean using natural cues.",
                        "options": {},
                        "correct_answers": ["Pacific", "pacific"],
                        "explanation": "Tại [00:05]: 'across the vast expanse of the Pacific Ocean.'",
                        "timestamp": "00:05",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q32",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "European sailors later navigated using instruments like the compass and ...",
                        "options": {},
                        "correct_answers": ["sextants", "sextant"],
                        "explanation": "Tại [00:18]: 'with compasses and sextants'.",
                        "timestamp": "00:18",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q33",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Wayfinders memorized the horizon as a 32-point ... rose.",
                        "options": {},
                        "correct_answers": ["compass", "compass rose"],
                        "explanation": "Tại [00:32]: 'conceptualizing the horizon as a 32-point compass rose.'",
                        "timestamp": "00:32",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q34",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "During daytime, navigators detected land reflections by sensing ocean ...",
                        "options": {},
                        "correct_answers": ["swells", "swell"],
                        "explanation": "Tại [00:48]: 'navigators relied extensively on ocean swells.'",
                        "timestamp": "00:48",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q35",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Navigators judged swell rhythm from the motion of the double-hulled ...",
                        "options": {},
                        "correct_answers": ["canoe", "canoes"],
                        "explanation": "Tại [00:48]: 'feeling the rhythm and pitch of the double-hulled canoe'.",
                        "timestamp": "00:48",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q36",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Proximity to shore was indicated by homeward flights of terrestrial ...",
                        "options": {},
                        "correct_answers": ["seabirds", "birds"],
                        "explanation": "Tại [01:08]: 'flight trajectories of terrestrial seabirds, such as terns and noddies'.",
                        "timestamp": "01:08",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q37",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Greenish cloud tints were created by light reflecting off shallow ...",
                        "options": {},
                        "correct_answers": ["lagoons", "lagoon", "lagoon waters"],
                        "explanation": "Tại [01:25]: 'reflecting a greenish tint cast by shallow lagoon waters beneath'.",
                        "timestamp": "01:25",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q38",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Navigation training devices were constructed as ... charts.",
                        "options": {},
                        "correct_answers": ["stick", "stick charts"],
                        "explanation": "Tại [01:42]: 'physical teaching devices known as stick charts.'",
                        "timestamp": "01:42",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q39",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Teaching charts were woven from coconut fronds and ... shells.",
                        "options": {},
                        "correct_answers": ["cowrie", "cowry"],
                        "explanation": "Tại [01:42]: 'Crafted from coconut frond midribs and cowrie shells'.",
                        "timestamp": "01:42",
                        "word_limit": 1,
                    },
                    {
                        "id": "cam21_lis_01_q40",
                        "section_order": 4,
                        "type": "NOTE_COMPLETION",
                        "stem": "Polynesian voyaging reached as far south-west as New ...",
                        "options": {},
                        "correct_answers": ["Zealand", "zealand"],
                        "explanation": "Tại [02:02]: 'from Hawaii in the north to New Zealand in the southwest'.",
                        "timestamp": "02:02",
                        "word_limit": 1,
                    },
                ],
            },
        ],
    }

    return exam


def append_to_reading_bank():
    reading_bank_path = PROJECT_ROOT / "data" / "reading_bank.json"
    if not reading_bank_path.exists():
        print(f"File không tồn tại: {reading_bank_path}")
        return

    data = json.loads(reading_bank_path.read_text(encoding="utf-8"))
    test_meta, passages = get_cam21_reading_test()

    if isinstance(data, dict):
        tests = data.setdefault("tests", [])
        existing_test_ids = {t["id"] for t in tests if "id" in t}
        if test_meta["id"] not in existing_test_ids:
            tests.append(test_meta)

        p_list = data.setdefault("passages", [])
        existing_p_ids = {p["id"] for p in p_list if "id" in p}
        for p in passages:
            if p["id"] not in existing_p_ids:
                p_list.append(p)
    elif isinstance(data, list):
        existing_p_ids = {p["id"] for p in data if "id" in p}
        for p in passages:
            if p["id"] not in existing_p_ids:
                data.append(p)

    reading_bank_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã append Cambridge 21 Reading Test 1 vào {reading_bank_path}")


def append_to_listening_bank():
    listening_bank_path = PROJECT_ROOT / "data" / "listening_bank.json"
    if not listening_bank_path.exists():
        print(f"File không tồn tại: {listening_bank_path}")
        return

    data = json.loads(listening_bank_path.read_text(encoding="utf-8"))
    exam = get_cam21_listening_test()

    if isinstance(data, list):
        existing_ids = {e["id"] for e in data if "id" in e}
        if exam["id"] not in existing_ids:
            data.append(exam)
    elif isinstance(data, dict):
        exams = data.setdefault("exams", [])
        existing_ids = {e["id"] for e in exams if "id" in e}
        if exam["id"] not in existing_ids:
            exams.append(exam)

    listening_bank_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã append Cambridge 21 Listening Test 1 vào {listening_bank_path}")


if __name__ == "__main__":
    append_to_reading_bank()
    append_to_listening_bank()
