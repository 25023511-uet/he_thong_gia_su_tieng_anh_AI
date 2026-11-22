-- ============================================================================
-- SEED DATA: 3 BÀI ĐỌC HIỂU IELTS ACADEMIC KÈM CÂU HỎI VÀ ĐÁP ÁN CÓ SẴN
-- ============================================================================
USE english_tutor_ai;

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, supported_types, is_active) VALUES
('reading_01', 'Follow your nose: Olfaction, Memory and Emotion', 'Psychology & Sensory Science (IELTS Academic)', 'IELTS 6.5 - 7.5 (B2/C1)', 'Follow your nose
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
the senses— information that the brain then uses to decide what it is perceiving.', '["MATCHING_HEADINGS", "MULTIPLE_CHOICE"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('r1_q1', 'reading_01', 1, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph A:', 'i - Remembering the past more clearly', 'ii - Bringing back painful memories', 'iii - Originally an alarm signal', 'ix - Conflicting views', 'D', 'Đoạn A nêu bật hai luồng quan điểm trái ngược nhau (Conflicting views): một bên tin rằng liệu pháp mùi hương (aromatherapy) hỗ trợ điều trị sa sút trí tuệ, trong khi các đánh giá y khoa cho thấy hầu như không có bằng chứng lâm sàng chứng minh hiệu quả thực sự ngoài hiệu ứng giả dược.'),
('r1_q2', 'reading_01', 2, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph C:', 'iii - Originally an alarm signal', 'iv - The physical effects of scent versus image', 'vii - Protection against unperceived risks', 'viii - The overriding power of sight and sound', 'A', 'Đoạn C giải thích nguồn gốc tiến hóa của khứu giác: mùi hương ban đầu đóng vai trò như một kỹ năng sinh tồn thiết yếu, là tín hiệu cảnh báo để động vật tiếp cận hoặc tránh xa nguy hiểm (\'because smell was initially a survival skill: a signal to approach or to avoid\').'),
('r1_q3', 'reading_01', 3, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph D:', 'i - Remembering the past more clearly', 'ii - Bringing back painful memories', 'v - Checking unreliable evidence', 'vi - Reinforcing one sense with another', 'B', 'Đoạn D phân tích chi tiết khả năng của mùi hương trong việc vô tình khơi gợi lại những ký ức chấn thương, đau đớn trong quá khứ của bệnh nhân tâm lý (\'smells to act as traumatic reminders\').'),
('r1_q4', 'reading_01', 4, 'MATCHING_HEADINGS', 'Choose the correct heading for Paragraph G:', 'iv - The physical effects of scent versus image', 'v - Checking unreliable evidence', 'vi - Reinforcing one sense with another', 'ix - Conflicting views', 'C', 'Đoạn G kết luận rằng việc kết hợp đồng thời kích thích khứu giác và thị giác giúp não bộ phản hồi nhanh và chính xác hơn, minh chứng cho sự củng cố qua lại giữa các giác quan (\'Reinforcing one sense with another\').'),
('r1_q5', 'reading_01', 5, 'MULTIPLE_CHOICE', 'According to the passage, what is the finding regarding the effectiveness of aromatherapy for dementia?', 'It has been unequivocally proven to cure memory loss in all trials.', 'It only works when administered in high-pressure medical environments.', 'Evidence suggests it largely works if the patient believes it will work.', 'Doctors strictly advise against using aromatherapy due to toxic chemicals.', 'C', 'Đoạn A trích dẫn: \'systematic review of health care databases found almost no evidence... Other findings suggest that aromatherapy works only if you believe it will.\''),
('r1_q6', 'reading_01', 6, 'MULTIPLE_CHOICE', 'What is researcher Rachel Herz\'s key conclusion regarding human emotion and olfaction?', 'Smell operates completely independently of all neurological emotions.', 'The part of the brain that controls emotion literally grew out of the part controlling smell.', 'Visual imagery is far more emotionally potent than olfactory triggers.', 'Human olfactory capabilities have declined by 90% since early civilization.', 'B', 'Đoạn C ghi rõ phát biểu của Rachel Herz: \'The part of the brain that controls emotion literally grew out of the part of the brain that controls smell.\'')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, supported_types, is_active) VALUES
('reading_02', 'Water Treatment: The Reed Bed System', 'Environmental Science & Ecology (IELTS Academic)', 'IELTS 6.0 - 7.0 (B2)', 'Water Treatment 2 : Reed Bed
In recent years, it has been shown that plants, more accurately roots, play a crucial
part in purifying dirty water before it enters seas and rivers. In 15th-century Britain,
dirty water was purified by passing through the wetlands. People began to realize
that the “natural” way of water purification was effective. Nowadays subsurface flow
wetlands (SSFW) are a common alternative in Europe for the treatment of
wastewater in rural areas, Mainly in the last 10 to 12 years there has been a
significant growth in the number and size of the systems in use. The conventional
mechanism of water purification used in big cities where there are large volumes of
water to be purified is inappropriate in rural areas.
The common reed has the ability to transfer oxygen from its leaves, down through
its stem and rhizomes, and out via its root system. As a result of this action, a very
high population of microorganisms occurs in the root system, in zones of aerobic,
anoxic, and anaerobic conditions. As the waste water moves very slowly through the
mass of reed roots, this liquid can be successfully treated. The reason why they are
so effective is often because within the bed’s root sector, natural biological, physical
and chemical processes interact with one another to degrade or remove a good
range of pollutants.
Dirty water from households, farms and factories consume a lot of oxygen in the
water, which will lead to the death of aquatic creatures. Several aquatic plants are
important in purifying water. They not only absorb carbon dioxide and release
oxygen into the water, improving the environment for fish, but absorb nutrients
from the welter as well. Britain and the G.S. differ in their preference of plants to
purify water. Bulrushes (Scirpus spp.) and rushes (Juncus spp.) are excellent water
purifiers. They remove excess nutrients from the water as well as oil and bacteria
such as Escherichia coli and Salmonella. However, algae grow freely in summer and
die off in winter. Their remains foul the bottom of the pool.
Artificial reed beds purify water in both horizontal and downflow ways. The reeds
succeed best when a dense layer of root hairs has formed. It takes three years for
the roots to fully develop. Which type of wetland a certain country applies varies
widely depending on the country in Europe and its main lines of development.
Besides the development of horizontal or vertical flow wetlands for wastewater
treatment, the use of wetlands for sludge treatment has been very successful in
Europe. Some special design lines offer the retention of microbiological organisms in
constructed wetlands, the treatment of agricultural wastewater, treatment of some
kinds of industrial waste- water, and the control of diffuse pollution.
If the water is slightly polluted, a horizontal system is used. Horizontal-flow wetlands
may be of two types: free-water surface-flow (FWF) or sub-surface water-flow (SSF).
In the former the effluent flows freely above the sand/gravel bed in which the reeds
etc. are planted; in the latter effluent passes through the sand/gravel bed. In
FWF-type wetlands, effluent is treated by plant stems, leaves and rhizomes. Such
FWF wetlands are densely planted and typically have water-depths of less than 0.4m.
However, dense planting can limit the diffusion of oxygen into the water. These
systems work particularly well for low strength effluents or effluents that have
undergone some forms of pretreatment and play an invaluable role in tertiary
treatment and the polishing of effluents. The horizontal reed flow system uses a long
reed bed, where the liquid slowly flows horizontally through. The length of the reed
bed is about 100 meters. The downside of horizontal reed beds is that they use up
lots of land space and they do take quite a long time to produce clean water.
A vertical flow (downflow) reed bed is a sealed, gravel filled trench with reeds
growing in it. The reeds in a downflow system are planted in a bed 60cm deep. In
vertical flow reed beds, the wastewater is applied to the top of the reed bed, flows
down through a rhizome zone with sludge as a substrate, then through a root zone
with sand as a substrate, followed by a layer of gravel for drainage, and is collected
in an under drainage system of large stones. The effluent flows onto the surface of
the bed and percolates slowly through the different layers into an outlet pipe, which
leads to a horizontal flow bed where it is cleaned by millions of bacteria, algae, fungi,
and microorganisms that digest the waste, including sewage. There is no standing
water so there should be no unpleasant smells.
Vertical flow reed bed systems are much more effective than horizontal flow reed-
beds not only in reducing biochemical oxygen demanded (BOD) and suspended
solids (SS) levels but also in reducing ammonia levels and eliminating smells. Usually
considerably smaller than horizontal flow beds, they are capable of handling much
stronger effluents which contain heavily polluted matters and have a longer lifetime
value. A vertical reed bed system works more efficiently than a horizontal reed bed
system, but it requires more management, and its reed beds are often operated for
a few days then rested, so several beds and a distribution system are needed.
The natural way of water purification has many advantages over the conventional
mechanism. The natural way requires less expenditure for installation, operation and
maintenance. Besides, it looks attractive and can improve the surrounding landscape.
Reed beds are natural habitats found in floodplains, waterlogged depressions and
estuaries. The natural bed systems are a biologically proved, an environmentally
friendly and visually unobtrusive way of treating wastewater, and have the extra
virtue of frequently being better than mechanical wastewater treatment systems.
Over the medium to long term reed bed systems are, in most cases, more cost
effective to install than any other wastewater treatment. They are naturally
environmentally sound protecting groundwater, dams, creeks, rivers and estuaries.', '["TRUE_FALSE_NOT_GIVEN", "MULTIPLE_CHOICE"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('r2_q1', 'reading_02', 1, 'TRUE_FALSE_NOT_GIVEN', 'The reed bed system is a conventional method for water treatment in urban areas.', 'TRUE', 'FALSE', 'NOT GIVEN', NULL, 'B', 'Bài đọc nêu rõ: \'The conventional mechanism of water purification used in big cities... is inappropriate in rural areas\' và hệ thống bãi sậy (reed bed) là giải pháp thay thế dành cho khu vực nông thôn (rural), không phải phương pháp truyền thống ở đô thị (urban).'),
('r2_q2', 'reading_02', 2, 'TRUE_FALSE_NOT_GIVEN', 'In the reed roots, there is a series of natural processes that help break down pollutants.', 'TRUE', 'FALSE', 'NOT GIVEN', NULL, 'A', 'Đoạn 2 khẳng định: \'natural biological, physical and chemical processes interact with one another to degrade or remove a good range of pollutants.\''),
('r2_q3', 'reading_02', 3, 'TRUE_FALSE_NOT_GIVEN', 'Escherichia coli is the most difficult bacteria to eliminate in natural wastewater systems.', 'TRUE', 'FALSE', 'NOT GIVEN', NULL, 'C', 'Bài viết có đề cập đến việc loại bỏ các loại vi khuẩn có hại, nhưng không có thông tin nào so sánh hay khẳng định E. coli là vi khuẩn \'khó tiêu diệt nhất\' (most difficult).'),
('r2_q4', 'reading_02', 4, 'MULTIPLE_CHOICE', 'What is one of the primary advantages of the natural reed bed water purification system?', 'It completely prevents regional flash flooding.', 'It operates with low running costs compared to complex industrial plants.', 'It can function even when completely frozen in polar climates.', 'It produces drinking water within five seconds of entry.', 'B', 'Hệ thống bãi lau sậy tự nhiên tận dụng cơ chế sinh thái học nên chi phí vận hành và bảo trì thấp hơn rất nhiều so với các nhà máy lọc hóa chất công nghiệp đắt đỏ.'),
('r2_q5', 'reading_02', 5, 'MULTIPLE_CHOICE', 'How do common reeds enable micro-organisms to purify wastewater effectively?', 'By transferring oxygen from leaves down through stems and rhizomes into the root system.', 'By absorbing all liquid moisture directly into their foliage.', 'By releasing natural chemical antibiotics into surrounding soil.', 'By altering local atmospheric weather conditions.', 'A', 'Đoạn 2 nêu rõ: \'The common reed has the ability to transfer oxygen from its leaves, down through its stem and rhizomes, and out via its root system... a very high population of microorganisms occurs.\'')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);

INSERT INTO reading_passages (passage_id, title, topic, level, passage_text, supported_types, is_active) VALUES
('reading_03', 'The Nature of Yawning: Biology and Social Psychology', 'Evolutionary Biology & Cognitive Psychology (IELTS Academic)', 'IELTS 6.0 - 7.5 (B2/C1)', 'The nature of Yawning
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
physically exert themselves at any given moment.', '["MATCHING_INFORMATION", "MATCHING_FEATURES", "MULTIPLE_CHOICE"]', 1)
ON DUPLICATE KEY UPDATE title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), supported_types = VALUES(supported_types);

INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES
('r3_q1', 'reading_03', 1, 'MATCHING_INFORMATION', 'Which paragraph explains that humans\' mere thoughts or imagination can trigger yawning?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph D', 'C', 'Đoạn C phân tích hiện tượng lây truyền ngáp ở con người mang tính tâm lý sâu sắc: thậm chí việc đọc, nghĩ về hoặc tưởng tượng tiếng ngáp cũng có thể khiến người khác ngáp theo.'),
('r3_q2', 'reading_03', 2, 'MATCHING_INFORMATION', 'Which paragraph mentions the theory that yawning regulates brain temperature?', 'Paragraph A', 'Paragraph B', 'Paragraph C', 'Paragraph E', 'B', 'Đoạn B trình bày cơ chế tản nhiệt não bộ: việc hít thở sâu và kéo dãn cơ hàm khi ngáp giúp đưa dòng máu mát hơn lên não nhằm duy trì hiệu suất hoạt động trí não tối ưu.'),
('r3_q3', 'reading_03', 3, 'MATCHING_INFORMATION', 'Which paragraph discusses evidence disproving earlier traditional beliefs about yawning?', 'Paragraph A', 'Paragraph B', 'Paragraph D', 'Paragraph F', 'B', 'Đoạn B đề cập đến các thí nghiệm bác bỏ giả thuyết cũ cho rằng ngáp là phản xạ để bù đắp sự thiếu hụt oxy trong phổi/máu.'),
('r3_q4', 'reading_03', 4, 'MATCHING_FEATURES', 'Which university conducted research demonstrating that autistic children are significantly less susceptible to contagious yawning?', 'University of Albany', 'University of Leeds', 'University of London', 'University of Cambridge', 'C', 'Đoạn E chỉ rõ: \'Another study, led by Atsushi Senju, a cognitive researcher at the University of London... Since autistics have difficulty feeling empathy, then they shouldn\'t be susceptible to contagious yawning.\''),
('r3_q5', 'reading_03', 5, 'MATCHING_FEATURES', 'Which university\'s study discovered that there is no gender difference in contagious yawning, but it correlates with empathy?', 'University of Albany', 'University of Leeds', 'University of London', 'Harvard University', 'B', 'Nghiên cứu của University of Leeds (Đoạn D) theo dõi phản xạ ngáp tự nhiên và xác nhận không có sự khác biệt giữa nam và nữ, nhưng tỉ lệ ngáp lây truyền cao hơn ở người có chỉ số đồng cảm cao.')
ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), correct_option = VALUES(correct_option), explanation = VALUES(explanation);
