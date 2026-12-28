# Retrieval and answer benchmark

All meetings are synthetic and written for this project. Each row uses one-based inclusive utterance positions. The pair column links meetings on the same topic. Evidence lists the two positions behind the combined question. The original retrieval and answer files use English questions. The separate `retrieval-gold-other-language.jsonl` file has 15 questions each in Spanish, French, German and Ukrainian. Each group covers five passages in English and ten passages in other languages. The retrieval and tag counts below cover the original file. The language column describes the meeting.

| Item | Count |
| --- | ---: |
| en | 31 |
| webvtt | 8 |
| paraphrase | 126 |
| speaker | 25 |
| time | 19 |
| multi | 40 |
| srt | 8 |
| whisper | 8 |
| speaker-lines | 11 |
| paragraphs | 8 |
| es | 3 |
| cross-language | 54 |
| fr | 3 |
| de | 3 |
| uk | 3 |
| meetings | 43 |
| retrieval | 240 |
| answers | 60 |
| unanswerable | 15 |
| distractors | 6 |
| speaker/time | 44 |

| ID | Language | Topic | Pair | Evidence |
| --- | --- | --- | --- | --- |
| harbor-west | en | Ferry service | harbor-east | 1,3 |
| harbor-east | en | Ferry service | harbor-west | 1,3 |
| pine-school | en | School lunch | oak-school | 1,3 |
| oak-school | en | School lunch | pine-school | 1,3 |
| north-garden | en | Community planting | south-garden | 1,3 |
| south-garden | en | Community planting | north-garden | 1,3 |
| ice-core | en | Polar research | - | 1,3 |
| roof-solar | en | Solar installation | - | 1,3 |
| library-loans | en | Library loans | - | 1,3 |
| hill-radio | en | Radio broadcast | - | 1,3 |
| otter-count | en | Wildlife survey | - | 1,3 |
| pottery-kiln | en | Ceramics | - | 1,3 |
| orchard-frost | en | Fruit farming | - | 1,3 |
| canal-lock | en | Canal repair | - | 1,3 |
| reef-dive | en | Marine survey | - | 1,3 |
| winter-shelter | en | Emergency housing | - | 1,3 |
| brass-rehearsal | en | Orchestra rehearsal | - | 1,3 |
| glass-show | en | Glass exhibition | - | 1,3 |
| shadow-puppets | en | Puppet theatre | - | 1,3 |
| clay-studio | en | Pottery workshop | - | 1,3 |
| mural-planning | en | Public mural | - | 1,3 |
| river-relay | en | Rowing race | - | 1,3 |
| indoor-league | en | Indoor football | - | 1,3 |
| trail-cycling | en | Cycling event | - | 1,3 |
| swim-trials | en | Swimming trials | - | 1,3 |
| market-stall | en | Farmers market | - | 1,3 |
| shoe-shop | en | Footwear retail | - | 1,3 |
| book-counter | en | Bookshop sales | - | 1,3 |
| ceramic-line | en | Tile production | - | 1,3 |
| bottle-plant | en | Bottle production | - | 1,3 |
| lamp-assembly | en | Lamp assembly | - | 1,3 |
| faros | es | Lighthouse tours | - | 1,3 |
| huerto | es | Community garden | - | 1,3 |
| ceramica | es | Pottery workshop | - | 1,3 |
| ruches | fr | Apiary inspection | - | 1,3 |
| costumes | fr | Theatre costumes | - | 1,3 |
| velos | fr | Bicycle repair clinic | - | 1,3 |
| sternwarte | de | Observatory evening | - | 1,3 |
| baeckerei | de | Bakery trial | - | 1,3 |
| kanu | de | Canoe excursion | - | 1,3 |
| uk-garden | uk | Herb garden | - | 1,3 |
| uk-theatre | uk | Stage rehearsal | - | 1,3 |
| uk-workshop | uk | Bicycle repair | - | 1,3 |

## Stop words

Lowercase each query and its evidence. Compare words after removing the stop words for the query language.

- en a an the and or of to in on at by for from with is are was were be been has have had do does did will would can could should what which who when where why how it its they their we our you your he she that this as if but not no
- es el la los las un una de del al en por para con y o que qué cuál quién cuándo dónde cómo es son fue se su
- fr le la les un une des du de à en pour par avec et ou que qui quel quelle quand où comment est sont a ont se
- de der die das den dem ein eine einen in von zu für mit und oder was wer wann wo wie ist sind war hat wurde
- uk що хто де коли як який яка які чи і та або в у на до з за для від під про
