-- ============================================================================
-- SEED DATA: NGÂN HÀNG CÂU HỎI TRẮC NGHIỆM GỐC CHO 8 CHUYÊN ĐỀ (N1..N8)
-- Phân bố: 4 câu hỏi chuẩn / chuyên đề x 8 chuyên đề = 32 câu hỏi trắc nghiệm
-- ============================================================================

USE english_tutor_ai;

INSERT INTO questions (
    node_id, content, option_a, option_b, option_c, option_d,
    correct_option, difficulty, source_type, static_explanation, is_active
) VALUES
-- ----------------------------------------------------------------------------
-- N1: Động từ "To Be" (am/is/are/was/were)
-- ----------------------------------------------------------------------------
('N1', 'She ___ a dedicated English teacher at the international school.', 'is', 'are', 'am', 'be', 'A', 1, 'BANK_STATIC', 'Chủ ngữ số ít ngôi thứ ba "She" đi với động từ to be "is" ở hiện tại đơn.', 1),
('N1', 'We ___ at home yesterday because of the heavy rain.', 'was', 'were', 'are', 'been', 'B', 1, 'BANK_STATIC', 'Trạng từ "yesterday" chỉ quá khứ đơn, chủ ngữ số nhiều "We" dùng "were".', 1),
('N1', 'I ___ very interested in learning artificial intelligence.', 'am', 'is', 'are', 'be', 'A', 1, 'BANK_STATIC', 'Đại từ nhân xưng ngôi thứ nhất "I" luôn đi với "am" ở hiện tại đơn.', 1),
('N1', 'The students ___ excited about the upcoming field trip tomorrow.', 'is', 'am', 'are', 'was', 'C', 1, 'BANK_STATIC', 'Chủ ngữ số nhiều "The students" đi với to be "are" ở hiện tại.', 1),

-- ----------------------------------------------------------------------------
-- N2: Trợ động từ (Do/Does/Did & Have/Has)
-- ----------------------------------------------------------------------------
('N2', '___ your brother work in a multinational technology company?', 'Do', 'Does', 'Is', 'Are', 'B', 1, 'BANK_STATIC', 'Chủ ngữ ngôi thứ ba số ít "your brother" dùng trợ động từ "Does" trong câu nghi vấn hiện tại đơn.', 1),
('N2', 'I ___ not watch that movie last night because I was exhausted.', 'did', 'do', 'does', 'was', 'A', 1, 'BANK_STATIC', 'Trạng từ "last night" chỉ thì quá khứ đơn, câu phủ định với động từ thường mượn trợ động từ "did not".', 1),
('N2', 'They ___ not have enough time to finish the final exam.', 'does', 'do', 'are', 'is', 'B', 1, 'BANK_STATIC', 'Chủ ngữ số nhiều "They" trong câu phủ định thì hiện tại đơn đi với trợ động từ "do not".', 1),
('N2', 'She ___ already finished her homework before dinner.', 'have', 'has', 'is', 'did', 'B', 1, 'BANK_STATIC', 'Trợ động từ hoàn thành "has" đi kèm với chủ ngữ số ít "She" và phân từ 2 "finished".', 1),

-- ----------------------------------------------------------------------------
-- N3: Động từ Bất quy tắc & Phân từ 2 (V3/V-ed)
-- ----------------------------------------------------------------------------
('N3', 'He has ___ his car keys somewhere in the office again.', 'lose', 'lost', 'losing', 'loses', 'B', 1, 'BANK_STATIC', 'Sau trợ động từ hoàn thành "has" bắt buộc dùng dạng quá khứ phân từ (V3) của "lose" là "lost".', 1),
('N3', 'The expensive vase was accidentally ___ by the playful cat.', 'broken', 'broke', 'break', 'breaking', 'A', 2, 'BANK_STATIC', 'Cấu trúc bị động "was + V3", dạng phân từ 2 của động từ bất quy tắc "break" là "broken".', 1),
('N3', 'She has ___ three cups of coffee this morning.', 'drink', 'drank', 'drunk', 'drinking', 'C', 1, 'BANK_STATIC', 'Phân từ 2 (V3) của động từ bất quy tắc "drink" là "drunk" (drink - drank - drunk).', 1),
('N3', 'The letter was ___ in neat handwriting.', 'write', 'wrote', 'written', 'writing', 'C', 2, 'BANK_STATIC', 'Dạng phân từ 2 (V3) của động từ "write" là "written" (write - wrote - written).', 1),

-- ----------------------------------------------------------------------------
-- N4: Thì Hiện tại đơn (Present Simple)
-- ----------------------------------------------------------------------------
('N4', 'Water ___ at 100 degrees Celsius under standard atmospheric pressure.', 'boil', 'boils', 'boiling', 'boiled', 'B', 2, 'BANK_STATIC', 'Diễn tả chân lý khoa học, sự thật hiển nhiên thì chia hiện tại đơn. Danh từ không đếm được "Water" chia động từ thêm s: "boils".', 1),
('N4', 'My parents seldom ___ up late on Sunday mornings.', 'wake', 'wakes', 'woke', 'waking', 'A', 2, 'BANK_STATIC', 'Chủ ngữ số nhiều "My parents" đi với động từ nguyên thể "wake". Trạng từ tần suất "seldom" chỉ thói quen.', 1),
('N4', 'The train to Hanoi ___ at 6:00 AM every single day.', 'leave', 'leaves', 'leaving', 'left', 'B', 2, 'BANK_STATIC', 'Lịch trình tàu xe cố định chia thì hiện tại đơn; chủ ngữ "The train" số ít nên động từ là "leaves".', 1),
('N4', 'John never ___ coffee before going to bed.', 'drink', 'drinks', 'drinking', 'drank', 'B', 2, 'BANK_STATIC', 'Chủ ngữ số ít "John" kết hợp thói quen ở hiện tại đơn thì động từ chia "drinks".', 1),

-- ----------------------------------------------------------------------------
-- N5: Thì Hiện tại tiếp diễn (Present Continuous)
-- ----------------------------------------------------------------------------
('N5', 'Listen! Someone ___ the piano beautifully in the music room upstairs.', 'plays', 'is playing', 'are playing', 'played', 'B', 2, 'BANK_STATIC', 'Dấu hiệu mệnh lệnh "Listen!" báo hiệu hành động đang diễn ra tại thời điểm nói: S + is/am/are + V-ing.', 1),
('N5', 'The children ___ board games in the living room right now.', 'play', 'are playing', 'is playing', 'plays', 'B', 2, 'BANK_STATIC', 'Trạng từ "right now" đi với danh từ số nhiều "The children" chia hiện tại tiếp diễn: "are playing".', 1),
('N5', 'Look at those dark clouds! It ___ soon.', 'rains', 'is raining', 'is going to rain', 'rained', 'C', 2, 'BANK_STATIC', 'Dự đoán có bằng chứng cụ thể trước mắt ("dark clouds") dùng cấu trúc tương lai gần / tiếp diễn "is going to rain".', 1),
('N5', 'Why ___ you ___ that funny hat at the moment?', 'do / wear', 'are / wearing', 'did / wear', 'have / worn', 'B', 2, 'BANK_STATIC', 'Dấu hiệu "at the moment" chia thì hiện tại tiếp diễn dạng câu hỏi: "are you wearing".', 1),

-- ----------------------------------------------------------------------------
-- N6: Thì Quá khứ đơn (Past Simple)
-- ----------------------------------------------------------------------------
('N6', 'Two days ago, my whole family ___ to Da Nang for our summer vacation.', 'go', 'went', 'has gone', 'goes', 'B', 2, 'BANK_STATIC', 'Trạng từ "Two days ago" chỉ mốc thời gian đã chấm dứt trong quá khứ, chia quá khứ đơn (V2 của go là "went").', 1),
('N6', 'She ___ not attend the board meeting yesterday morning.', 'does', 'did', 'is', 'was', 'B', 2, 'BANK_STATIC', 'Phủ định của thì quá khứ đơn với động từ thường "attend" dùng trợ động từ "did not".', 1),
('N6', 'They ___ a new house in the suburb last month.', 'buy', 'bought', 'have bought', 'buying', 'B', 2, 'BANK_STATIC', 'Thời điểm xác định "last month" trong quá khứ, chia V2 của buy là "bought".', 1),
('N6', 'When I was young, I often ___ swimming in the nearby river.', 'go', 'went', 'gone', 'going', 'B', 2, 'BANK_STATIC', 'Thói quen trong quá khứ ("When I was young") chia quá khứ đơn "went".', 1),

-- ----------------------------------------------------------------------------
-- N7: Thì Hiện tại hoàn thành (Present Perfect)
-- ----------------------------------------------------------------------------
('N7', 'We have known each other ___ more than five years.', 'since', 'for', 'in', 'at', 'B', 3, 'BANK_STATIC', 'Thì hiện tại hoàn thành: đi với khoảng thời gian ("more than five years") dùng giới từ "for".', 1),
('N7', 'She has lived and worked in Tokyo ___ October 2020.', 'since', 'for', 'from', 'during', 'A', 3, 'BANK_STATIC', 'Đi với mốc thời gian cụ thể trong quá khứ ("October 2020") kéo dài đến hiện tại dùng "since".', 1),
('N7', 'I have ___ submitted my assignment to the instructor.', 'yet', 'already', 'ever', 'never', 'B', 3, 'BANK_STATIC', '"Already" đứng giữa have/has và V3 trong câu khẳng định hiện tại hoàn thành để diễn tả việc vừa hoàn tất.', 1),
('N7', 'Have you ___ visited a European country before?', 'ever', 'never', 'already', 'yet', 'A', 3, 'BANK_STATIC', 'Câu hỏi trải nghiệm trong thì hiện tại hoàn thành dùng từ "ever" (đã từng).', 1),

-- ----------------------------------------------------------------------------
-- N8: Câu bị động cơ bản (Passive Voice)
-- ----------------------------------------------------------------------------
('N8', 'This famous historical novel ___ written by Nguyen Du hundreds of years ago.', 'is', 'was', 'were', 'has been', 'B', 3, 'BANK_STATIC', 'Câu bị động trong quá khứ: S + was/were + V3. Chủ ngữ "This famous novel" số ít đi với "was written".', 1),
('N8', 'Fresh newspapers ___ delivered to our doorstep by the boy every morning.', 'is', 'are', 'was', 'were', 'B', 3, 'BANK_STATIC', 'Hành động lặp lại "every morning", câu bị động hiện tại đơn với danh từ số nhiều "newspapers" dùng "are delivered".', 1),
('N8', 'The new bridge will be ___ by the construction team next year.', 'build', 'built', 'building', 'builds', 'B', 3, 'BANK_STATIC', 'Cấu trúc bị động của thì tương lai đơn: will + be + V3 ("built").', 1),
('N8', 'English ___ by millions of people across the globe as a second language.', 'speaks', 'is spoken', 'are spoken', 'was spoken', 'B', 3, 'BANK_STATIC', 'Chân lý ở hiện tại, chủ ngữ "English" là danh từ không đếm được, câu bị động dùng "is spoken".', 1);
