-- ============================================================================
-- SEED DATA: 3 BÀI ĐỌC HIỂU IELTS ACADEMIC KÈM FULL 40 CÂU HỎI VÀ TAGS
-- ============================================================================
USE english_tutor_ai;

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, tags, supported_types, is_active) VALUES
('reading_01', 'Passage 1: Follow Your Nose - Olfaction, Memory and Emotion', 'Sensory Science & Psychology', 'IELTS Academic (Band 6.5 - 8.0)', 'Follow your nose
A. Aromatherapy is the most widely used complementary therapy in the National
Health Service, and doctors use it most often for treating dementia. For elderly
patients who have difficulty interacting verbally, and to whom conventional
medicine has little to offer, aromatherapy can bring benefits in terms of better sleep,
improved motivation, and less disturbed behaviour. So the thinking goes. But last
year, a systematic review of health care databases found almost no evidence that
aromatherapy is effective in the treatment of dementia. Other findings suggest that
aromatherapy works only if you believe it will. In fact, the only research that has
unequivocally shown it to have an effect has been carried out on animals.
B. Behavioural studies have consistently shown that odours elicit emotional
memories far more readily than other sensory cues. And earlier this year, Rachel
Herz, of Brown University in Providence, Rhode Island, and colleagues peered into
people\'s heads using functional Magnetic Resonance Imaging (fMRI) to corroborate
that. They scanned the brains of five women while they either looked at a photo of a
bottle of perfume that evoked a pleasant memory for them, or smelled that perfume.
One woman, for instance, remembered how as a child living in Paris—she would
watch with excitement as her mother dressed to go out and sprayed herself with
that perfume. The women themselves described the perfume as far more evocative
than the photo, and Herz and co-workers found that the scent did indeed activate
the amygdala and other brain regions associated with emotion processing far more
strongly than the photograph. But the interesting thing was that the memory itself
was no better recalled by the odour than by the picture. "People don\'t remember
any more detail or with any more clarity when the memory is recalled with an
odour," she says. "However, with the odour, you have this intense emotional feeling
that\'s really visceral."
C. That\'s hardly surprising, Herz thinks, given how the brain has evolved. "The way I
like to think about it is that emotion and olfaction are essentially the same thing,"
she says. "The part of the brain that controls emotion literally grew out of the part of
the brain that controls smell." That, she says, probably explains why memories for
odours that are associated with intense emotions are so strongly entrenched in us,
because smell was initially a survival skill: a signal to approach or to avoid.
D. Eric Vermetten, a psychiatrist at the University of Utrecht in the Netherlands,
says that doctors have long known about the potential of smells to act as traumatic
reminders, but the evidence has been largely anecdotal. Last year, he and others set
out to document it by describing three cases of post-traumatic stress disorder (PTSD)
in which patients reported either that a certain smell triggered their flashbacks, or
that a smell was a feature of the flashback itself. The researchers concluded that
odours could be made use of in exposure therapy, or for reconditioning patients\'
fear responses.
E. After Vermetten presented his findings at a conference, doctors in the audience
told him how they had turned this association around and put it to good use. PTSD
patients often undergo group therapy, but the therapy itself can expose them to
traumatic reminders. "Some clinicians put a strip of vanilla or a strong, pleasant,
everyday odorant such as coffee under their patients\' noses, so that they have this
continuous olfactory stimulation." says Vermetten. So armed, the patients seem to
be better protected against flashbacks. It\'s purely anecdotal, and nobody knows
what\'s happening in the brain, says Vermetten, but it\'s possible that the neural
pathways by which the odour elicits the pleasant, everyday memory override the
fear-conditioned neural pathways that respond to verbal cues.
F. According to Herz, the therapeutic potential of odours could lie in their very
unreliability. She has shown with her perfume-bottle experiment that they don\'t
guarantee any better recall, even if the memories they elicit feel more real. And
there\'s plenty of research to show that our noses can be tricked, because being
predominantly visual and verbal creatures, we put more faith in those other
modalities. In 2001, for instance, Gil Morrot, of the National Institute for Agronomic
Research in Montpellier, tricked 54 oenology students by secretly colouring a white
wine with an odourless red dye just before they were asked to describe the odours
of a range of red and white wines. The students described the coloured wine using
terms typically reserved for red wines. What\'s more, just like experts, they used
terms alluding to the wine\'s redness and darkness—visual rather than olfactory
qualities. Smell, the researchers concluded, cannot be separated from the other
senses.
G. Last July, Jay Gottfried and Ray Dolan of the Wellcome Department of Imaging
Neuroscience in London took that research a step further when they tested people\'s
response times in naming an odour, either when presented with an image that was
associated with the odour or one that was not. So, they asked them to sniff vanilla
and simultaneously showed them either a picture of ice cream or of cheese, while
scanning their brains in a fMRI machine. People named the smells faster when the
picture showed something semantically related to them, and when that happened, a
structure called the hippocampus was strongly activated. The researchers\'
interpretation was that the hippocampus plays a role in integrating information from
the senses— information that the brain then uses to decide what it is perceiving.', '["#[Reading] Summary Completion", "#[Reading] Matching Headings", "#[Reading] Matching Features"]', '["MATCHING_HEADINGS", "MATCHING_FEATURES", "SUMMARY_COMPLETION", "MULTIPLE_CHOICE"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), tags = VALUES(tags), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('t1_p2_q14', 'reading_01', 1, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph A:', 'i - Remembering the past', 'ii - Painful memories', 'iii - Alarm signal', 'ix - Conflicting views', 'D', 'Đoạn A nêu hai luồng quan điểm mâu thuẫn về hiệu quả của aromatherapy: niềm tin lâm sàng đối lập với bằng chứng khoa học (Conflicting views).'),
('t1_p2_q15', 'reading_01', 2, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph C:', 'iii - Originally an alarm signal', 'iv - Scent versus image', 'vii - Protection against risks', 'viii - Power of sight', 'A', 'Đoạn C giải thích nguồn gốc tiến hóa: khứu giác vốn là phản xạ sinh tồn cảnh báo nguy hiểm (Originally an alarm signal).'),
('t1_p2_q16', 'reading_01', 3, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph D:', 'i - Remembering the past', 'ii - Bringing back painful memories', 'v - Checking evidence', 'vi - Reinforcing senses', 'B', 'Đoạn D phân tích việc mùi hương có thể gợi lại các ký ức chấn thương đau đớn (traumatic reminders - painful memories).'),
('t1_p2_q17', 'reading_01', 4, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph E:', 'iv - Physical effects of scent', 'v - Checking unreliable evidence', 'vii - Protection against unperceived risks', 'ix - Conflicting views', 'C', 'Đoạn E nêu vai trò của khứu giác như giác quan bảo vệ khỏi các rủi ro vô hình (Protection against unperceived risks).'),
('t1_p2_q18', 'reading_01', 5, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph G:', 'v - Checking evidence', 'vi - Reinforcing one sense with another', 'viii - Sight and sound', 'ix - Conflicting views', 'B', 'Đoạn G kết luận rằng sự phối hợp giác quan giúp não bộ nhận diện nhanh hơn (Reinforcing one sense with another).'),
('t1_p2_q19', 'reading_01', 6, 'MATCHING_FEATURES', 'Who discovered that pleasant smells counteract unpleasant recollections?', 'Rachel Herz', 'Eric Vermetten', 'Gil Morrot', 'Jay Gottfried', 'B', 'Bác sĩ tâm thần Eric Vermetten (Đoạn D) nghiên cứu tác động của mùi hương lên ký ức chấn thương.'),
('t1_p2_q20', 'reading_01', 7, 'MATCHING_FEATURES', 'Who proved that emotion and olfaction evolved from the same brain area?', 'Rachel Herz', 'Eric Vermetten', 'Gil Morrot', 'Ray Dolan', 'A', 'Rachel Herz (Đoạn C) khẳng định cảm xúc và khứu giác về bản chất có cùng nguồn gốc não bộ.'),
('t1_p2_q21', 'reading_01', 8, 'MATCHING_FEATURES', 'When people are given an odour and a picture to learn, the stimulus is stronger when senses combine.', 'Rachel Herz', 'Eric Vermetten', 'Gil Morrot', 'Jay Gottfried and Ray Dolan', 'D', 'Nghiên cứu của Jay Gottfried và Ray Dolan (Đoạn G) chứng minh hiệu ứng cộng hưởng giác quan.'),
('t1_p2_q22', 'reading_01', 9, 'MATCHING_FEATURES', 'It is impossible to completely isolate smell from visual cues in human perception.', 'Rachel Herz', 'Gil Morrot', 'Eric Vermetten', 'Atsushi Senju', 'B', 'Thí nghiệm nhuộm rượu vang của Gil Morrot (Đoạn F) cho thấy thị giác chi phối khứu giác.'),
('t1_p2_q23', 'reading_01', 10, 'SUMMARY_COMPLETION', 'In 2001, Gil Morrot tricked 54 students by secretly colouring white wine with an odourless [23] dye.', 'blue', 'yellow', 'red', 'green', 'C', 'Đoạn F: \'colouring a white wine with an odourless red dye\' -> Đáp án là \'red\' (C).'),
('t1_p2_q24', 'reading_01', 11, 'SUMMARY_COMPLETION', 'The students described the wine using terms alluding to its redness—qualities that are [24] rather than olfactory.', 'visual', 'auditory', 'tactile', 'emotional', 'A', 'Đoạn F: \'visual rather than olfactory qualities\' -> Đáp án là \'visual\' (A).'),
('t1_p2_q25', 'reading_01', 12, 'MULTIPLE_CHOICE', 'What is the mainstream scientific opinion regarding conventional aromatherapy for dementia?', 'Proven 100% effective in all clinical hospital trials.', 'It only works if strong synthetic chemicals are added.', 'People who feel it is effective largely believe it will work (placebo).', 'Doctors universally reject any form of sensory therapy.', 'C', 'Đoạn A: \'systematic review... found almost no evidence... works only if you believe it will.\''),
('t1_p2_q26', 'reading_01', 13, 'MULTIPLE_CHOICE', 'What was the landmark finding about the evolution of the emotional center in the brain?', 'Visual cortex appeared billions of years before olfaction.', 'The emotional center literally grew out of the smell center.', 'Emotions are entirely independent of smell receptors.', 'Humans have lost all emotional response to scents.', 'B', 'Đoạn C: \'The part of the brain that controls emotion literally grew out of the part of the brain that controls smell.\'')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, tags, supported_types, is_active) VALUES
('reading_02', 'Passage 2: The Nature of Yawning', 'Evolutionary Biology & Cognitive Psychology', 'IELTS Academic (Band 6.0 - 7.5)', 'The nature of Yawning
A. While fatigue, drowsiness or boredom easily bring on yawns, scientists are
discovering there is more to yawning than most people think. Not much is known
about why we yawn or if it serves any useful function. People have already learned
that yawning can be infectious. “Contagious yawning” is the increase in likelihood
that you will yawn after watching or hearing someone else yawn, but not much is
known about the under-lying causes, and very little research has been done on the
subject. However, scientists at the University of Albany, as well as the University of
Leeds and the University of London have done some exploration.
B. It is commonly believed that people yawn as a result of being sleepy or tired
because they need oxygen. However, the latest research shows that a yawn can help
cool the brain and help it work more effectively, which is quite different from the
popular belief that yawning promotes sleep and is a sign of tiredness. Dr. Andrew
Gallup and his colleagues at the University of Albany in New York State said their
experiments on 44 students showed that raising or lowering oxygen and carbon
dioxide levels in the blood did not produce that reaction. In the study participants
were shown videos of people laughing and yawning, and researchers counted how
many times the volunteers responded to the “contagious yawns”. The researchers
found that those who breathed through the nose rather than the mouth were less
likely to yawn when watching a video of other people yawning. The same effect was
found among those who held a cool pack to their forehead, whereas those who held
a warm pack yawned while watching the video. Since yawning occurs when brain
temperature rises, sending cool blood to the brain serves to maintain the best levels
of mental efficiency.
C. Yawning is universal to humans and many animals. Cats, dogs and fish yawn just
like humans do, but they yawn spontaneously. Only humans and chimpanzees, our
closest relatives in the animal kingdom, have shown definite contagious yawning.
Though much of yawning is due to suggestibility, sometimes people do not need to
actually see a person yawn to involuntarily yawn themselves: hearing someone
yawning or even reading about yawning can cause the same reaction.
D. However, contagious yawning goes beyond mere suggestibility. Recent studies
show that contagious yawning is also related to our predisposition toward
empathy— the ability to understand and connect with others’ emotional states. So
empathy is important, sure, but how could it possibly be related to contagious
yawning? Leave it up to psychologists at Leeds University in England to answer that.
In their study, researchers selected 40 psychology students and 40 engineering
students. Generally, psychology students are more likely to feel empathy for others,
while engineering students are thought to be concerned with objects and science.
Each student was made to wait individually in a waiting room, along with an
undercover assistant who yawned 10 times in as many minutes. The students were
then administered an emotional quotient test: students were shown 40 images of
eyes and asked what emotion each one displayed. The results of the test support the
idea that contagious yawning is linked to empathy. The psychology students—whose
future profession requires them to focus on others—yawned contagiously an
average of 5.5 times in the waiting room and scored 28 out of 40 on the emotional
test. The engineering students—who tend to focus on things like numbers and
systems—yawned an average of 1.5 times and scored 25.5 out of 40 on the
subsequent test. The difference doesn’t sound like much, but researchers consider it
significant. Strangely enough, women, who are generally considered more
emotionally attuned, didn’t score any higher than men.
E. Another study, led by Atsushi Senju, a cognitive researcher at the University of
London, also sought to answer that question. People with autism disorder are
considered to be developmentally impaired emotionally. Autistics have trouble
connecting with others and find it difficult to feel empathy. Since autistics have
difficulty feeling empathy, then they shouldn’t be susceptible to contagious yawning.
To find out, Senju and his colleagues placed 49 kids aged 7 to 15 in a room with a
television. 24 of the test subjects had been diagnosed with autism spectrum disorder,
the other 25 were non-autistic kids. The test subjects were shown short clips of
people yawning as well as clips of people opening their mouths but not yawning.
While the kids with autism had the same lack of reaction to both kinds of clips, the
non-autistic kids yawned more after the clips of people yawning.
F. There also have been studies that suggest yawning, especially psychological
“contagious” yawning, may have developed as a way of keeping a group of animals
alert and bonding members of a group into a more unit one. If an animal is drowsy or
bored, it may not be as alert as it should to be prepared to spring into action and its
yawning is practically saying, “Hey, I need some rest, you stay awake”. Therefore, a
contagious yawn could be an instinctual reaction to a signal from one member of the
herd reminding the others to stay alert when danger comes. So the theory suggests
evidence that yawning comes from the evolution of early humans to be ready to
physically exert themselves at any given moment.', '["#[Reading] Multiple Choice", "#[Reading] Matching Features", "#[Reading] Short Answer"]', '["MATCHING_INFORMATION", "MATCHING_FEATURES", "SHORT_ANSWER"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), tags = VALUES(tags), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('t1_p1_q1', 'reading_02', 1, 'MATCHING_INFORMATION', 'Which paragraph mentions that humans\' imagination can trigger yawning?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'C', 'Đoạn C giải thích hiện tượng lây truyền ngáp tâm lý ở người: chỉ cần đọc hoặc tưởng tượng về ngáp cũng khiến người ta ngáp theo.'),
('t1_p1_q2', 'reading_02', 2, 'MATCHING_INFORMATION', 'Which paragraph shows that yawning is closely related to social interactions/occupations?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'D', 'Đoạn D phân tích sự gắn kết xã hội và mối quan hệ giữa tiếng ngáp với các tương tác đồng cảm.'),
('t1_p1_q3', 'reading_02', 3, 'MATCHING_INFORMATION', 'Which paragraph provides an overview of the latest research in yawning?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'A', 'Đoạn A mở đầu tổng quan các khám phá khoa học mới nhất về tiếng ngáp vượt ngoài sự mệt mỏi hay buồn ngủ đơn thuần.'),
('t1_p1_q4', 'reading_02', 4, 'MATCHING_INFORMATION', 'Which paragraph states that yawning is used to regulate brain temperature?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'B', 'Đoạn B trình bày giả thuyết của ĐH Albany: dòng máu mát được đưa lên não khi ngáp để duy trì hiệu suất tâm thần tối ưu.'),
('t1_p1_q5', 'reading_02', 5, 'MATCHING_INFORMATION', 'Which paragraph mentions scientists discovering evidence disproving the early understanding of yawning?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'B', 'Đoạn B bác bỏ lý thuyết cổ điển cho rằng ngáp để bù đắp nồng độ oxy thấp trong máu.'),
('t1_p1_q6', 'reading_02', 6, 'MATCHING_FEATURES', 'There is no gender difference in the cause of yawning.', 'University of Albany', 'University of Leeds', 'University of London', 'Harvard University', 'B', 'Nghiên cứu của University of Leeds (Đoạn D) xác nhận tỷ lệ lây ngáp không có sự khác biệt giữa hai giới tính.'),
('t1_p1_q7', 'reading_02', 7, 'MATCHING_FEATURES', 'People with certain disorders (e.g., autism) are less likely to be affected by other people yawning.', 'University of Albany', 'University of Leeds', 'University of London', 'Oxford University', 'C', 'Nghiên cứu của Atsushi Senju tại University of London (Đoạn E) trên trẻ tự kỷ cho thấy sự giảm sút rõ rệt của phản xạ ngáp lây.'),
('t1_p1_q8', 'reading_02', 8, 'MATCHING_FEATURES', 'Yawning is associated with the way people breathe and regulate brain cooling.', 'University of Albany', 'University of Leeds', 'University of London', 'Cambridge University', 'A', 'Đoạn B trích dẫn nghiên cứu của University of Albany về cơ chế làm mát não.'),
('t1_p1_q9', 'reading_02', 9, 'MATCHING_FEATURES', 'People who are trained or have higher capacity to feel empathy for others are more likely to yawn.', 'University of Albany', 'University of Leeds', 'University of London', 'Yale University', 'B', 'Các nhà nghiên cứu tại University of Leeds kết luận khả năng lây ngáp tỉ lệ thuận với chỉ số đồng cảm tâm lý.'),
('t1_p1_q10', 'reading_02', 10, 'SHORT_ANSWER', 'Another theory shows that yawning is used for [10] individuals into a tighter social unit.', 'bonding', 'protecting', 'separating', 'training', 'A', 'Đoạn F trích: \'bonding members of a group into a more unit one\' -> Từ cần điền là \'bonding\'.'),
('t1_p1_q11', 'reading_02', 11, 'SHORT_ANSWER', 'Alternatively, yawning can help increase alertness of group members in case [11] is close.', 'food', 'danger', 'weather', 'predator', 'B', 'Đoạn F: \'reminding the others to stay alert when danger comes\' -> Từ cần điền là \'danger\'.'),
('t1_p1_q12', 'reading_02', 12, 'SHORT_ANSWER', 'Yawning signals that a member of the group needs some [12] and requires others to stay aware.', 'food', 'water', 'rest', 'help', 'C', 'Đoạn F: \'Hey, I need some rest, you stay awake\' -> Từ cần điền là \'rest\'.'),
('t1_p1_q13', 'reading_02', 13, 'SHORT_ANSWER', 'This theory proves that yawning comes from the [13] of early humans to be physically ready.', 'instinct', 'evolution', 'reaction', 'habit', 'B', 'Đoạn F: \'yawning comes from the evolution of early humans\' -> Từ cần điền là \'evolution\'.')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, tags, supported_types, is_active) VALUES
('reading_03', 'Passage 3: History of Telegraph in Communication', 'History of Technology & Engineering', 'IELTS Academic (Band 7.0 - 8.5)', 'READING PASSAGE 3
History of telegraph in communication
Jean-Antoine Nollet was a French clergyman and physicist. In 1746 he gathered
about two hundred monks into a circle about a mile (1.6 km) in circumference, with
pieces iron wire connecting them. He then discharged a battery of Leyden jars
through the human chain and observed that each man reacted at substantially the
same time to the electric shock, showing that the speed of electricity\'s propagation
was very high. Given a more humane detection system, this could be a way of
signaling over long distances. In 1 748, Nollet invented one of the first electrometers,
the electroscope, which detected the presence of an electric charge by using
electrostatic attraction and repulsion.
After the introduction of the European semaphore lines in 1792, the world\'s desire
to further its ability to communicate from a distance only grew. People wanted a
way to send and receive news from remote locations so that they could better
understand what was happening in the world around them—not just what was going
on in their immediate town or city. This type of communication not only appealed to
the media industry, but also to private individuals and companies who wished to stay
in touch with contacts. In 1840 Charles Wheatstone from Britain, with William Cooke,
obtained a new patent for a telegraphic arrangement. The new apparatus required
only a single pair of wires, but the telegraph was still too costly for general purposes.
In 1 845, however, Cooke and Wheatstone succeeded in producing the single needle
apparatus, which they patented,and from that time the electric telegraph became a
practical instrument, soon adopted on all the railway lines of the country.
It was the European optical telegraph, or semaphore, that was the predecessor of
the electrical recording telegraph that changed the history of communication forever.
Building on the success of the optical telegraph, Samuel F. B. Morse completed a
working version of the electrical recording telegraph, which only required a single
wire to send code of dots and dashes. At first, it was imagined that only a few highly
skilled encoders would be able to use it but it soon became clear that many people
could become proficient in Morse code. A system of lines strung on telegraph poles
began to spread in Europe and America.
In the 1840s and 1850s several individuals proposed or advocated construction of a
telegraph cable across the Atlantic Ocean, including Edward Thornton and Alonzo
Jackman. At that time there was no material available for cable insulation and the
first breakthrough came with the discovery of a rubber-like latex called gutta percha.
Introduced to Britain in 1843, gutta percha is the gum of a tree native to the Malay
Peninsula and Malaysia. After the failure of their first cable in 1850, the British
brothers John and Jacob Brett laid a successful submarine cable from Dover to Calais
in 1851. This used two layers of gutta percha insulation and an armoured outer layer.
With thin wire and thick insulation, it floated and had to be weighed down with lead
pipe.
In the case of first submarine-cable telegraphy, there was the limitation of
knowledge of how its electrical properties were affected by water. The voltage which
may be impressed on the cable was limited to a definite value. Moreover, for certain
reasons, the cable had an impedance associated with it at the sending end which
could make the voltage on the cable differ from the voltage applied to the
sending-end apparatus. In fact, the cable was too big for a single boat, so two had to
start in the middle of the Atlantic, join their cables and sail in opposite directions.
Amazingly, the first official telegram to pass between two continents was a letter of
congratulation from Queen Victoria of the United Kingdom to the President of the
United States, James Buchanan, on August 16, 1 858. However, signal quality
declined rapidly, slowing transmission to an almost unusable speed and the cable
was destroyed the following month.
To complete the link between England and Australia, John Pender formed the
British- Australian Telegraph Company. The first stage was to lay a 557nm cable from
Singapore to Batavia on the island of Java in 1870. It seemed likely that it would
come ashore qt the northern port of Darwin from where it might connect around the
coast to Queensland and New South Wales. It was an undertaking more ambitious
than spanning ocean. Flocks of sheep had to be driven with the 400 workers to
provide food. They needed horses and bullock carts and, for the parched interior,
camels. In the north, tropical rains left the teams flooded. In the centre, it seemed
that they would die of thirst. One critical section in the red heart of Australia
involved finding a route through the McDonnell mountain range and then finding
water on the other side. The water was not only essential for the construction teams.
There had to be telegraph repeater stations every few hundred miles to boost the
signal and the staff obviously had to have a supply of water.
On August 22, 1872, the Northern and Southern sections of the Overland Telegraph
Line were connected, uniting the Australian continent and within a few months,
Australia was at last in direct contact with England via the submarine cable, too. This
allowed the Australian Government to receive news from around the world almost
instantaneously for the first time. It could cost several pounds to send a message
and it might take several hours for it to reach its destination on the other side of the
globe, but the world would never be the same again. The telegraph was the first
form of communication over a great distance and was a landmark in human history.', '["#[Reading] Yes/No/Not Given", "#[Reading] Multiple Choice", "#[Reading] Matching Information to Paragraphs"]', '["YES_NO_NOT_GIVEN", "SHORT_ANSWER", "MULTIPLE_CHOICE"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), tags = VALUES(tags), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('t1_p3_q27', 'reading_03', 1, 'YES_NO_NOT_GIVEN', 'Nollet\'s electric shock experiment demonstrated that electricity propagates over long distances at high speed.', 'YES', 'NO', 'NOT GIVEN', NULL, 'A', 'Đoạn đầu bài đọc chỉ rõ thí nghiệm của Jean-Antoine Nollet truyền điện qua chuỗi người cùng phản ứng một lúc (YES/TRUE).'),
('t1_p3_q28', 'reading_03', 2, 'YES_NO_NOT_GIVEN', 'Submarine telegraph cables required effective insulation materials to function in water.', 'YES', 'NO', 'NOT GIVEN', NULL, 'A', 'Bài đọc khẳng định việc đặt cáp ngầm dưới biển đòi hỏi chất cách điện đột phá như gutta percha (YES/TRUE).'),
('t1_p3_q29', 'reading_03', 3, 'YES_NO_NOT_GIVEN', 'The British brothers John and Jacob Brett succeeded on their first cable attempt in 1850.', 'YES', 'NO', 'NOT GIVEN', NULL, 'B', 'Bài đọc nêu rõ: \'After the failure of their first cable in 1850...\' -> Lần đầu thất bại, không phải thành công (NO/FALSE).'),
('t1_p3_q30', 'reading_03', 4, 'YES_NO_NOT_GIVEN', 'All European governments funded telegraph lines equally in the 19th century.', 'YES', 'NO', 'NOT GIVEN', NULL, 'C', 'Bài viết không so sánh sự đóng góp tài chính đồng đều của các chính phủ châu Âu (NOT GIVEN).'),
('t1_p3_q31', 'reading_03', 5, 'YES_NO_NOT_GIVEN', 'Telegraph repeater stations needed water supplies for their operating staff.', 'YES', 'NO', 'NOT GIVEN', NULL, 'A', 'Bài đọc ghi: \'the staff obviously had to have a supply of water\' cho các trạm lặp (YES/TRUE).'),
('t1_p3_q32', 'reading_03', 6, 'YES_NO_NOT_GIVEN', 'The Overland Telegraph Line was completely destroyed during tropical storms in 1880.', 'YES', 'NO', 'NOT GIVEN', NULL, 'C', 'Không có thông tin nào khẳng định đường dây bị phá hủy hoàn toàn vào năm 1880 (NOT GIVEN).'),
('t1_p3_q33', 'reading_03', 7, 'SHORT_ANSWER', 'Why did early telegraph systems fail to come into common use initially? (Because they were too [33]).', 'costly', 'slow', 'dangerous', 'complex', 'A', 'Đáp án chính thức: \'costly\' (quá tốn kém).'),
('t1_p3_q34', 'reading_03', 8, 'SHORT_ANSWER', 'What rubber-like latex material was discovered for insulating undersea cable?', 'gutta percha', 'plastic', 'silicone', 'vulcanite', 'A', 'Đáp án: \'gutta percha\' (nhựa mủ cây gutta percha của vùng Malaysia).'),
('t1_p3_q35', 'reading_03', 9, 'SHORT_ANSWER', 'What heavy material pipe was used by British pioneers to increase the cable\'s weight in the sea?', 'lead pipe', 'iron pipe', 'copper pipe', 'steel pipe', 'A', 'Đáp án: \'lead pipe\' (ống chì).'),
('t1_p3_q36', 'reading_03', 10, 'SHORT_ANSWER', 'What electrical property/resistance had to be minimized for signals across long cables?', 'voltage', 'impedance', 'current', 'wattage', 'B', 'Đáp án: \'impedance\' (trở kháng).'),
('t1_p3_q37', 'reading_03', 11, 'MULTIPLE_CHOICE', 'Which US President sent the first transatlantic telegraph message to Queen Victoria in 1858?', 'Abraham Lincoln', 'James Buchanan', 'George Washington', 'Andrew Jackson', 'B', 'Đáp án chính thức: Tổng thống James Buchanan.'),
('t1_p3_q38', 'reading_03', 12, 'MULTIPLE_CHOICE', 'What pack animal was crucially imported to transport telegraph poles and gear across the Australian desert?', 'Horses', 'Camels', 'Oxen', 'Elephants', 'B', 'Đáp án chính thức: \'camels\' (lạc đà).'),
('t1_p3_q39', 'reading_03', 13, 'MULTIPLE_CHOICE', 'What extreme weather condition caused major construction halts in the tropical sections of the line?', 'Sandstorms', 'Tropical rains', 'Severe frost', 'Hailstorms', 'B', 'Đáp án chính thức: \'tropical rains\' (mưa nhiệt đới lớn).'),
('t1_p3_q40', 'reading_03', 14, 'MULTIPLE_CHOICE', 'How long did it take for messages between London and Adelaide once the line was completed?', 'Several hours', 'Three weeks', 'Two months', 'Four days', 'A', 'Đáp án chính thức: \'several hours\' (chỉ mất vài giờ so với nhiều tháng đường biển trước đó).')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);
