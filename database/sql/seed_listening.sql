-- ============================================================================
-- SEED DATA: ĐỀ THI IELTS LISTENING CHUẨN 4 RECORDINGS - 40 CÂU HỎI & TAGS
-- ============================================================================
USE english_tutor_ai;

INSERT INTO listening_exams (id, title, category, time_limit_minutes) VALUES
('listening_ielts_01', 'Cambridge IELTS 18 - Practice Listening Test 1', 'IELTS Academic / General Training', 30)
ON DUPLICATE KEY UPDATE title = VALUES(title), category = VALUES(category), time_limit_minutes = VALUES(time_limit_minutes);

INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES
('lis_01_rec_01', 'listening_ielts_01', 1, 'Recording 1: Bicycle Rental Booking Inquiry', 'data/audio/listening_test1_sec1.mp3', '[00:05] Agent: Good morning, Peak Bike Rentals, how can I help you today?
[00:10] Jenny: Hello! I\'d like to hire a bicycle for next weekend, please.
[00:15] Agent: Certainly! May I take your name first?
[00:18] Jenny: Yes, it\'s Jenny Cooper. That\'s J-E-N-N-Y.
[00:25] Agent: Great, Jenny. And when exactly would you need the bicycle?
[00:30] Jenny: Well, I originally thought about the 14th, but let\'s make it the 15th of October, as my train arrives late on Friday.
[00:38] Agent: Perfect, starting Saturday the 15th. What type of bike are you looking for? We have road bikes, electric bikes, and mountain bikes.
[00:46] Jenny: We\'re planning to cycle around the lake trails in the national park, so definitely a mountain bike with good suspension.
[00:54] Agent: Excellent choice. Could I also have a contact telephone number?
[00:58] Jenny: Sure, my mobile number is 07955 32189.
[01:05] Agent: 07955 32189, got it. How would you like to pay? We accept card, online transfer, or cash on arrival.
[01:12] Jenny: I prefer paying by cash when I come to pick up the bike.
[01:25] Agent: Excellent. Now let me run through our rental packages and inclusions in this table.
[01:32] Agent: All rentals automatically include a safety helmet free of charge, fitted to your size.
[01:42] Jenny: That is great. Is there any refundable security deposit required on pickup?
[01:48] Agent: Yes, for mountain bikes, the refundable deposit is thirty-five pounds.
[01:55] Jenny: 35 pounds, noted. And does the bike come with any anti-theft equipment?
[02:02] Agent: Absolutely, every bike comes equipped with a heavy-duty combination lock.
[02:10] Jenny: Wonderful. Where is the designated drop-off point if we finish our trip in the city center?
[02:18] Agent: You can return the bike directly to our return booth right next to the central railway station.
[02:28] Jenny: Fantastic. What about insurance in case of accidental damage or punctures?
[02:35] Agent: We offer comprehensive insurance coverage for just 5 pounds extra per day.
[02:42] Jenny: That sounds very reasonable. Please include the insurance as well. Thank you!', 10, '["#[Listening] Note/Form Completion", "#[Listening] Table Completion"]')
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);

INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES
('lis_01_q01', 'lis_01_rec_01', 1, 1, 'FORM_COMPLETION', 'First name of customer: ...', '{}', '["Jenny", "jenny"]', 'Tại [00:18], khách hàng đánh vần rõ tên của mình: \'Yes, it\'s Jenny Cooper. That\'s J-E-N-N-Y.\'', '00:18', 1),
('lis_01_q02', 'lis_01_rec_01', 1, 2, 'FORM_COMPLETION', 'Date of bicycle hire: ... of October', '{}', '["15th", "15", "fifteenth"]', 'Bẫy tự sửa lời (self-correction) tại [00:30]: \'I originally thought about the 14th, but let\'s make it the 15th of October\'. Đáp án đúng là ngày 15.', '00:30', 1),
('lis_01_q03', 'lis_01_rec_01', 1, 3, 'FORM_COMPLETION', 'Type of bike chosen: ... bike', '{}', '["mountain", "mountain bike"]', 'Tại [00:46], khách hàng nói: \'so definitely a mountain bike with good suspension.\'', '00:46', 1),
('lis_01_q04', 'lis_01_rec_01', 1, 4, 'FORM_COMPLETION', 'Contact phone number: ...', '{}', '["0795532189", "07955 32189", "07955-32189"]', 'Tại [00:58], khách hàng cung cấp số điện thoại: \'my mobile number is 07955 32189\'.', '00:58', 2),
('lis_01_q05', 'lis_01_rec_01', 1, 5, 'FORM_COMPLETION', 'Payment method: Pay by ... on arrival', '{}', '["cash", "by cash"]', 'Tại [01:12], khách hàng nêu rõ: \'I prefer paying by cash when I come to pick up the bike.\'', '01:12', 1),
('lis_01_q06', 'lis_01_rec_01', 1, 6, 'TABLE_COMPLETION', 'Complimentary safety item included: a ...', '{}', '["helmet", "safety helmet"]', 'Tại [01:32], nhân viên nói: \'All rentals automatically include a safety helmet free of charge\'.', '01:32', 1),
('lis_01_q07', 'lis_01_rec_01', 1, 7, 'TABLE_COMPLETION', 'Refundable security deposit: £...', '{}', '["35", "thirty-five", "thirty five"]', 'Tại [01:48], nhân viên xác nhận: \'the refundable deposit is thirty-five pounds.\'', '01:48', 1),
('lis_01_q08', 'lis_01_rec_01', 1, 8, 'TABLE_COMPLETION', 'Anti-theft equipment provided: combination ...', '{}', '["lock", "heavy-duty lock"]', 'Tại [02:02], nhân viên nêu: \'every bike comes equipped with a heavy-duty combination lock.\'', '02:02', 1),
('lis_01_q09', 'lis_01_rec_01', 1, 9, 'TABLE_COMPLETION', 'City centre drop-off location: next to the railway ...', '{}', '["station", "railway station"]', 'Tại [02:18], nhân viên hướng dẫn: \'our return booth right next to the central railway station.\'', '02:18', 1),
('lis_01_q10', 'lis_01_rec_01', 1, 10, 'TABLE_COMPLETION', 'Optional daily protection cover: comprehensive ...', '{}', '["insurance", "insurance coverage"]', 'Tại [02:35], nhân viên thông báo: \'We offer comprehensive insurance coverage for just 5 pounds extra per day.\'', '02:35', 1)
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);

INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES
('lis_01_rec_02', 'listening_ielts_01', 2, 'Recording 2: Oakwood Community Center Facilities & Activities Tour', 'data/audio/listening_test1_sec2.mp3', '[00:00] Guide: Welcome everyone to the newly renovated Oakwood Community Center.
[00:15] Guide: Let me introduce the main features of our five primary facility zones.
[00:25] Guide: First, the Indoor Heated Swimming Pool. Children under 5 enjoy completely free admission when accompanied by an adult.
[00:40] Guide: Second, our Fitness & Yoga Studio. Because of high demand, all participants must book sessions in advance via our mobile app.
[00:55] Guide: Third, the Outdoor Tennis Courts. These courts are illuminated and available strictly on weekends for public recreational use.
[01:10] Guide: Fourth, the Community Art Workshop. This creative space is exclusively dedicated to senior citizens and local students during weekdays.
[01:25] Guide: Finally, the Main Auditorium. Please take note that it is currently closed for acoustic upgrades and under renovation until next month.
[01:45] Guide: Now, moving to our weekly activity schedule:
[01:55] Guide: On Mondays, we host the Healthy Cooking Club at 10 AM in the kitchen.
[02:08] Guide: Wednesdays are reserved for the Guided Nature Walk around the lake trails starting at 9 AM.
[02:20] Guide: Fridays feature the Senior Social Tea Dance in the lounge.
[02:32] Guide: Saturdays are our busiest days with the Youth Badminton League running all afternoon.
[02:45] Guide: And Sundays conclude with the Family Gardening Workshop in the community greenhouse.', 10, '["#[Listening] Matching"]')
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);

INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES
('lis_01_q11', 'lis_01_rec_02', 2, 1, 'MATCHING', 'Indoor Heated Swimming Pool - Match with policy:', '{"A": "Free access for children under 5", "B": "Available strictly on weekends", "C": "Requires prior mobile app booking", "D": "Under renovation until next month", "E": "Exclusively for seniors and students"}', '["A"]', 'Tại [00:25], hướng dẫn viên nói: \'Children under 5 enjoy completely free admission when accompanied by an adult.\'', '00:25', 1),
('lis_01_q12', 'lis_01_rec_02', 2, 2, 'MATCHING', 'Fitness & Yoga Studio - Match with policy:', '{"A": "Free access for children under 5", "B": "Available strictly on weekends", "C": "Requires prior mobile app booking", "D": "Under renovation until next month", "E": "Exclusively for seniors and students"}', '["C"]', 'Tại [00:40], hướng dẫn viên nói: \'all participants must book sessions in advance via our mobile app.\'', '00:40', 1),
('lis_01_q13', 'lis_01_rec_02', 2, 3, 'MATCHING', 'Outdoor Tennis Courts - Match with policy:', '{"A": "Free access for children under 5", "B": "Available strictly on weekends", "C": "Requires prior mobile app booking", "D": "Under renovation until next month", "E": "Exclusively for seniors and students"}', '["B"]', 'Tại [00:55], hướng dẫn viên nói: \'available strictly on weekends for public recreational use.\'', '00:55', 1),
('lis_01_q14', 'lis_01_rec_02', 2, 4, 'MATCHING', 'Community Art Workshop - Match with policy:', '{"A": "Free access for children under 5", "B": "Available strictly on weekends", "C": "Requires prior mobile app booking", "D": "Under renovation until next month", "E": "Exclusively for seniors and students"}', '["E"]', 'Tại [01:10], hướng dẫn viên nói: \'exclusively dedicated to senior citizens and local students during weekdays.\'', '01:10', 1),
('lis_01_q15', 'lis_01_rec_02', 2, 5, 'MATCHING', 'Main Auditorium - Match with policy:', '{"A": "Free access for children under 5", "B": "Available strictly on weekends", "C": "Requires prior mobile app booking", "D": "Under renovation until next month", "E": "Exclusively for seniors and students"}', '["D"]', 'Tại [01:25], hướng dẫn viên nói: \'currently closed for acoustic upgrades and under renovation until next month.\'', '01:25', 1),
('lis_01_q16', 'lis_01_rec_02', 2, 6, 'MATCHING', 'Healthy Cooking Club - Match with the day of the week:', '{"A": "Monday", "B": "Wednesday", "C": "Friday", "D": "Saturday", "E": "Sunday"}', '["A", "Monday"]', 'Tại [01:55], người nói nêu rõ: \'On Mondays, we host the Healthy Cooking Club at 10 AM\'.', '01:55', 1),
('lis_01_q17', 'lis_01_rec_02', 2, 7, 'MATCHING', 'Guided Nature Walk - Match with the day of the week:', '{"A": "Monday", "B": "Wednesday", "C": "Friday", "D": "Saturday", "E": "Sunday"}', '["B", "Wednesday"]', 'Tại [02:08], người nói nêu: \'Wednesdays are reserved for the Guided Nature Walk around the lake trails\'.', '02:08', 1),
('lis_01_q18', 'lis_01_rec_02', 2, 8, 'MATCHING', 'Senior Social Tea Dance - Match with the day of the week:', '{"A": "Monday", "B": "Wednesday", "C": "Friday", "D": "Saturday", "E": "Sunday"}', '["C", "Friday"]', 'Tại [02:20], người nói nêu: \'Fridays feature the Senior Social Tea Dance in the lounge.\'', '02:20', 1),
('lis_01_q19', 'lis_01_rec_02', 2, 9, 'MATCHING', 'Youth Badminton League - Match with the day of the week:', '{"A": "Monday", "B": "Wednesday", "C": "Friday", "D": "Saturday", "E": "Sunday"}', '["D", "Saturday"]', 'Tại [02:32], người nói nêu: \'Saturdays are our busiest days with the Youth Badminton League running all afternoon.\'', '02:32', 1),
('lis_01_q20', 'lis_01_rec_02', 2, 10, 'MATCHING', 'Family Gardening Workshop - Match with the day of the week:', '{"A": "Monday", "B": "Wednesday", "C": "Friday", "D": "Saturday", "E": "Sunday"}', '["E", "Sunday"]', 'Tại [02:45], người nói kết luận: \'And Sundays conclude with the Family Gardening Workshop in the community greenhouse.\'', '02:45', 1)
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);

INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES
('lis_01_rec_03', 'listening_ielts_01', 3, 'Recording 3: Academic Tutorial on Offshore Wind Farm Engineering', 'data/audio/listening_test1_sec3.mp3', '[00:00] Tutor: Come in, Mark and Sarah. How is your project on offshore wind energy coming along?
[00:10] Mark: We need to finalize who is taking responsibility for the upcoming presentation milestones.
[00:20] Sarah: I will handle the background literature review on aerodynamic efficiency.
[00:32] Mark: That frees me up to collect and analyze turbine performance data from the North Sea test site.
[00:44] Sarah: For formulating the statistical predictive model, I think we should definitely collaborate and do that together.
[00:56] Tutor: Good idea. And the environmental impact chapter?
[01:05] Sarah: I have already gathered marine ecology sources, so I\'ll write that draft alone.
[01:15] Mark: And I will take charge of designing the final visual slide presentation and infographic diagrams.
[01:30] Tutor: Now look at this engineering schematic diagram of an offshore wind turbine structure.
[01:40] Tutor: At the top of the tower, letter A represents the nacelle, housing the gearbox and generator.
[01:52] Mark: And letter B marks the aerodynamic rotor blades that capture kinetic wind energy.
[02:05] Tutor: Exactly. Moving below the water surface, letter C shows the heavy monopile foundation anchored into the seabed.
[02:18] Sarah: Letter D indicates the high-voltage subsea power cable carrying electricity back to shore.
[02:30] Tutor: Correct, and letter E at the base of the cluster is the offshore transformer substation where voltage is stepped up.', 10, '["#[Listening] Matching", "#[Listening] Map/Plan/Diagram Labelling"]')
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);

INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES
('lis_01_q21', 'lis_01_rec_03', 3, 1, 'MATCHING', 'Literature review on aerodynamic efficiency - Assigned to:', '{"A": "Sarah", "B": "Mark", "C": "Both Sarah and Mark"}', '["A", "Sarah"]', 'Tại [00:20], Sarah nói: \'I will handle the background literature review on aerodynamic efficiency.\'', '00:20', 1),
('lis_01_q22', 'lis_01_rec_03', 3, 2, 'MATCHING', 'Turbine performance data analysis - Assigned to:', '{"A": "Sarah", "B": "Mark", "C": "Both Sarah and Mark"}', '["B", "Mark"]', 'Tại [00:32], Mark nói: \'That frees me up to collect and analyze turbine performance data\'.', '00:32', 1),
('lis_01_q23', 'lis_01_rec_03', 3, 3, 'MATCHING', 'Statistical predictive model formulation - Assigned to:', '{"A": "Sarah", "B": "Mark", "C": "Both Sarah and Mark"}', '["C", "Both Sarah and Mark"]', 'Tại [00:44], Sarah đề xuất: \'we should definitely collaborate and do that together.\'', '00:44', 1),
('lis_01_q24', 'lis_01_rec_03', 3, 4, 'MATCHING', 'Environmental impact draft - Assigned to:', '{"A": "Sarah", "B": "Mark", "C": "Both Sarah and Mark"}', '["A", "Sarah"]', 'Tại [01:05], Sarah nói: \'I\'ll write that draft alone.\'', '01:05', 1),
('lis_01_q25', 'lis_01_rec_03', 3, 5, 'MATCHING', 'Final slide presentation and infographics - Assigned to:', '{"A": "Sarah", "B": "Mark", "C": "Both Sarah and Mark"}', '["B", "Mark"]', 'Tại [01:15], Mark nói: \'And I will take charge of designing the final visual slide presentation\'.', '01:15', 1),
('lis_01_q26', 'lis_01_rec_03', 3, 6, 'MAP_PLAN_DIAGRAM_LABELLING', 'Diagram Label A (Housing housing gearbox and generator): ...', '{}', '["nacelle", "the nacelle"]', 'Tại [01:40], giảng viên chỉ rõ: \'At the top of the tower, letter A represents the nacelle\'.', '01:40', 1),
('lis_01_q27', 'lis_01_rec_03', 3, 7, 'MAP_PLAN_DIAGRAM_LABELLING', 'Diagram Label B (Components capturing kinetic wind energy): ...', '{}', '["rotor blades", "blades"]', 'Tại [01:52], Mark giải thích: \'letter B marks the aerodynamic rotor blades\'.', '01:52', 2),
('lis_01_q28', 'lis_01_rec_03', 3, 8, 'MAP_PLAN_DIAGRAM_LABELLING', 'Diagram Label C (Underwater structure anchored into seabed): ...', '{}', '["monopile foundation", "seabed foundation", "foundation"]', 'Tại [02:05], giảng viên mô tả: \'letter C shows the heavy monopile foundation anchored into the seabed.\'', '02:05', 2),
('lis_01_q29', 'lis_01_rec_03', 3, 9, 'MAP_PLAN_DIAGRAM_LABELLING', 'Diagram Label D (Conducting electricity back to shore): ...', '{}', '["subsea cable", "power cable", "subsea power cable"]', 'Tại [02:18], Sarah chỉ ra: \'Letter D indicates the high-voltage subsea power cable\'.', '02:18', 2),
('lis_01_q30', 'lis_01_rec_03', 3, 10, 'MAP_PLAN_DIAGRAM_LABELLING', 'Diagram Label E (Base installation where voltage is stepped up): transformer ...', '{}', '["substation", "transformer substation"]', 'Tại [02:30], giảng viên kết luận: \'letter E at the base of the cluster is the offshore transformer substation\'.', '02:30', 1)
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);

INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES
('lis_01_rec_04', 'listening_ielts_01', 4, 'Recording 4: Academic Lecture on Marine Biodiversity & Conservation Technologies', 'data/audio/listening_test1_sec4.mp3', '[00:00] Lecturer: Good morning, ladies and gentlemen. In today\'s lecture on oceanography and marine conservation, we will explore recent technological breakthroughs in monitoring pelagic ecosystems.
[00:20] Lecturer: The primary driver destabilizing tropical habitats is the gradual rise in sea surface temperature.
[00:35] Lecturer: This thermal stress directly triggers massive bleaching events among shallow-water coral colonies.
[00:50] Lecturer: Concurrently, chemical alterations alter water salinity, disrupting the osmotic balance of coastal larvae.
[01:05] Lecturer: To assess these impacts, marine biologists closely track the annual migration routes of apex predators.
[01:20] Lecturer: Researchers now rely on miniaturized satellite transmitters attached to dorsal fins to map coordinate pathways in real time.
[01:38] Lecturer: In addition, passive acoustic hydrophone arrays are deployed across trenches to record underwater vocalizations and identify species density.
[01:55] Lecturer: Unfortunately, the greatest human-induced threat to cetaceans remains acoustic pollution generated by commercial shipping vessels.
[02:12] Lecturer: Effective conservation requires establishing designated marine sanctuaries where all extractive activities are prohibited.
[02:28] Lecturer: Furthermore, regulating commercial fisheries with strict quota enforcement prevents food chain collapse.
[02:45] Lecturer: Ultimately, preserving pelagic ecosystems demands robust international cooperation and binding treaty commitments.', 10, '["#[Listening] Note/Form Completion"]')
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);

INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES
('lis_01_q31', 'lis_01_rec_04', 4, 1, 'NOTE_COMPLETION', 'Key threat: Gradual increase in ocean surface ...', '{}', '["temperature", "water temperature"]', 'Tại [00:20], giảng viên nhấn mạnh: \'primary driver destabilizing tropical habitats is the gradual rise in sea surface temperature.\'', '00:20', 1),
('lis_01_q32', 'lis_01_rec_04', 4, 2, 'NOTE_COMPLETION', 'Severe damage observed in shallow-water ... colonies', '{}', '["coral", "coral reef"]', 'Tại [00:35], giảng viên nêu: \'massive bleaching events among shallow-water coral colonies.\'', '00:35', 1),
('lis_01_q33', 'lis_01_rec_04', 4, 3, 'NOTE_COMPLETION', 'Chemical fluctuations lead to changes in ocean ...', '{}', '["salinity", "water salinity"]', 'Tại [00:50], giảng viên nói: \'chemical alterations alter water salinity, disrupting the osmotic balance\'.', '00:50', 1),
('lis_01_q34', 'lis_01_rec_04', 4, 4, 'NOTE_COMPLETION', 'Scientists monitor the seasonal ... routes of large marine predators', '{}', '["migration", "migration routes"]', 'Tại [01:05], giảng viên giải thích: \'marine biologists closely track the annual migration routes of apex predators.\'', '01:05', 1),
('lis_01_q35', 'lis_01_rec_04', 4, 5, 'NOTE_COMPLETION', 'Transmitters tracking animals are linked to ... systems', '{}', '["satellite", "satellites"]', 'Tại [01:20], giảng viên nêu: \'rely on miniaturized satellite transmitters attached to dorsal fins\'.', '01:20', 1),
('lis_01_q36', 'lis_01_rec_04', 4, 6, 'NOTE_COMPLETION', 'Species density measured using underwater ... hydrophones', '{}', '["acoustic", "passive acoustic"]', 'Tại [01:38], giảng viên nói: \'passive acoustic hydrophone arrays are deployed across trenches\'.', '01:38', 1),
('lis_01_q37', 'lis_01_rec_04', 4, 7, 'NOTE_COMPLETION', 'Major danger from commercial shipping: acoustic ...', '{}', '["pollution", "noise pollution"]', 'Tại [01:55], giảng viên phân tích: \'greatest human-induced threat to cetaceans remains acoustic pollution\'.', '01:55', 1),
('lis_01_q38', 'lis_01_rec_04', 4, 8, 'NOTE_COMPLETION', 'Habitat protection requires setting up marine ...', '{}', '["sanctuaries", "reserves", "marine sanctuaries"]', 'Tại [02:12], giảng viên chỉ rõ: \'establishing designated marine sanctuaries where all extractive activities are prohibited.\'', '02:12', 1),
('lis_01_q39', 'lis_01_rec_04', 4, 9, 'NOTE_COMPLETION', 'Enforcing catch quotas on commercial ... prevents ecosystem collapse', '{}', '["fisheries", "fishing fleets"]', 'Tại [02:28], giảng viên nói: \'regulating commercial fisheries with strict quota enforcement\'.', '02:28', 1),
('lis_01_q40', 'lis_01_rec_04', 4, 10, 'NOTE_COMPLETION', 'Global success depends on effective international ...', '{}', '["cooperation", "collaboration"]', 'Tại [02:45], giảng viên kết luận: \'demands robust international cooperation and binding treaty commitments.\'', '02:45', 1)
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);

INSERT INTO listening_exams (id, title, category, time_limit_minutes) VALUES
('listening_ielts_02', 'IELTS Academic Listening Simulation - Practice Test 2', 'IELTS Academic', 30)
ON DUPLICATE KEY UPDATE title = VALUES(title), category = VALUES(category), time_limit_minutes = VALUES(time_limit_minutes);

INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES
('sec_02_rec_01', 'listening_ielts_02', 1, 'Recording 1: Student Accommodation Inquiry', 'data/audio/listening_test2_sec1.mp3', '[00:00] Officer: Student housing office, how can I assist you?', 5, '["#[Listening] Note/Form Completion"]')
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);

INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES
('lis_02_q01', 'sec_02_rec_01', 1, 1, 'FORM_COMPLETION', 'Type of room required: ... room', '{}', '["single", "single room"]', 'Sinh viên muốn đặt phòng đơn.', '00:15', 1)
ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);
