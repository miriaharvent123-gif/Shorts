# Add your own lines; every line becomes one new video.
WORDS = """apple|A1|A round fruit, often red|I eat an apple every day.
bread|A1|Bakers make it with flour|We need some fresh bread.
chair|A1|You sit on it|Please take a chair.
water|A1|You drink it|Can I have some water?
house|A1|A place where people live|Their house is very big.
river|A1|It flows to the sea|We swim in the river.
school|A1|Children learn here|She walks to school.
window|A1|You look through it|Open the window, please.
orange|A1|A fruit and a colour|This orange is sweet.
pencil|A1|You write with it|May I borrow your pencil?
kitchen|A1|You cook here|Dad is in the kitchen.
morning|A1|The start of the day|I run in the morning.
doctor|A1|Helps you when you are ill|You should see a doctor.
market|A2|You buy food here|The market opens early.
island|A2|Land with water all around|They live on an island.
ticket|A2|You need it to travel|I bought a train ticket.
bridge|A2|It crosses a river|Walk across the bridge.
pillow|A2|Your head rests on it|This pillow is soft.
forest|A2|A place full of trees|We got lost in the forest.
wallet|A2|It holds your money|I left my wallet at home.
weather|A2|Sun, rain or snow|The weather is nice today.
holiday|A2|Time away from work|We are on holiday.
library|A2|You borrow books here|The library is quiet.
journey|B1|Travel from place to place|It was a long journey.
receipt|B1|Proof that you paid|Keep your receipt.
advice|B1|Help about what to do|Thanks for the advice.
crowded|B1|Full of people|The bus was crowded.
borrow|B1|Take now, give back later|Can I borrow your phone?
improve|B1|To become better|I want to improve my English.
healthy|B1|Not ill, good for you|Eat healthy food.
garden|A1|Flowers grow here|New word: garden.
banana|A1|A long yellow fruit|New word: banana.
mother|A1|Your female parent|New word: mother.
flower|A1|It smells nice|New word: flower.
summer|A1|The hot season|New word: summer.
winter|A1|The cold season|New word: winter.
family|A1|Parents and children|New word: family.
friend|A1|Someone you like a lot|New word: friend.
cheese|A1|It is made from milk|New word: cheese.
animal|A1|A dog or a lion|New word: animal.
yellow|A1|The colour of the sun|New word: yellow.
dinner|A1|The evening meal|New word: dinner.
rabbit|A1|It has long ears|New word: rabbit.
monkey|A1|It loves to climb|New word: monkey.
bottle|A1|It holds drinks|New word: bottle.
pocket|A1|A small bag in your clothes|New word: pocket.
candle|A1|It gives light with a flame|New word: candle.
mirror|A1|You see yourself in it|New word: mirror.
butter|A1|You spread it on toast|New word: butter.
jacket|A1|A short coat|New word: jacket.
airport|A2|Planes take off here|New word: airport.
blanket|A2|It keeps you warm in bed|New word: blanket.
ceiling|A2|The top of a room|New word: ceiling.
dentist|A2|A doctor for teeth|New word: dentist.
passport|A2|You need it abroad|New word: passport.
umbrella|A2|Use it in the rain|New word: umbrella.
village|A2|Smaller than a town|New word: village.
message|A2|You send it by phone|New word: message.
hungry|A2|You want to eat|New word: hungry.
thirsty|A2|You want to drink|New word: thirsty.
expensive|A2|It costs a lot|New word: expensive.
dangerous|A2|Not safe|New word: dangerous.
mountain|A2|A very high hill|New word: mountain.
neighbour|A2|Lives next to you|New word: neighbour.
luggage|A2|Bags for a trip|New word: luggage.
lesson|A2|A time for learning|New word: lesson.
mistake|A2|Something done wrong|New word: mistake.
museum|A2|You see old things here|New word: museum.
stairs|A2|You climb them|New word: stairs.
quiet|A2|With little noise|New word: quiet.
achieve|B1|To reach a goal|New word: achieve.
arrange|B1|To plan or organise|New word: arrange.
audience|B1|People watching a show|New word: audience.
behaviour|B1|The way you act|New word: behaviour.
comfortable|B1|Feeling relaxed|New word: comfortable.
confident|B1|Sure of yourself|New word: confident.
decision|B1|A choice you make|New word: decision.
environment|B1|The natural world|New word: environment.
experience|B1|What you learn by doing|New word: experience.
furniture|B1|Tables chairs and beds|New word: furniture.
generous|B1|Happy to give|New word: generous.
knowledge|B1|What you know|New word: knowledge.
opinion|B1|What you think|New word: opinion.
patient|B1|Able to wait calmly|New word: patient.
recommend|B1|To suggest as good|New word: recommend.
suddenly|B1|Quickly and unexpectedly|New word: suddenly."""

# sentence|level|right|wrong|wrong|rule
CHOICES = """She ___ to work by bus.|A1|goes|go|going|He, she, it: add -s
There ___ two cats in the garden.|A1|are|is|be|Plural: there are
I ___ coffee right now.|A1|am drinking|drink|drinks|Right now: am + -ing
My birthday is ___ May.|A1|in|on|at|Months take "in"
The class starts ___ Monday.|A1|on|in|at|Days take "on"
He ___ like fish.|A1|doesn't|don't|isn't|He + doesn't
We ___ a film last night.|A2|watched|watch|watching|Last night: past tense
This bag is ___ than mine.|A2|heavier|more heavy|heaviest|Short adjective: -er
I have lived here ___ 2020.|B1|since|for|from|A start point: since
I have known him ___ ten years.|B1|for|since|during|A length of time: for
If it rains, we ___ at home.|B1|will stay|stayed|would stay|Real condition: will
She is good ___ maths.|A2|at|in|on|good at something
I enjoy ___ books.|B1|reading|to read|read|enjoy + -ing
You ___ wear a seat belt.|A2|must|must to|musts|must + verb
How ___ money do you have?|A1|much|many|lot|Uncountable: much
Yesterday I ___ my keys.|A2|lost|lose|losed|lose, lost, lost"""

# word|word|word|odd one|level|reason
ODD = """Dog|Cat|Horse|Table|A1|A table is not an animal
Red|Blue|Green|Chair|A1|A chair is not a colour
Monday|Friday|Sunday|June|A1|June is a month
Shirt|Jacket|Dress|Spoon|A2|You can't wear a spoon
Nose|Ear|Knee|Sock|A2|A sock is not a body part
Train|Bus|Plane|Bridge|A2|A bridge is not a vehicle
Happy|Glad|Cheerful|Angry|B1|Angry is not a happy word
Run|Jump|Swim|Sleepy|B1|Sleepy is not a verb"""
