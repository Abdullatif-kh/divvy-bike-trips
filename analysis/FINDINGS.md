# Extra analysis: what the data says about the city (checked with Python)

Data: Divvy July 2019 (557,048 clean trips). October 2019 (Divvy Q4 file) is used only for the university question. Weather: Open-Meteo daily archive for Chicago. Every number below comes from our data, and the real events are checked on the internet (links at the end). Scripts: `prep.py`, `make_extras_maps.py`, `make_extras_charts.py`, `make_gif.py` in this folder; the pictures are written to `figures/analysis/`. The October table is stored in `july_vs_october.csv` and the weather in `weather_july2019.csv`.

## Pictures (folder `figures/analysis/`)
| File | What it shows |
|---|---|
| `01_Before_After_Chicago.png` | The same graph without a map (only longitude and latitude) and on the real map of Chicago |
| `02_Tourists_vs_Commuters_Map.png` | Every station coloured by the share of tourists (casual riders): orange = tourists, blue = commuters |
| `03_Commuter_Tide_Map.png` | Morning and evening: where bikes arrive and where they leave (the offices and Union Station) |
| `04_Holiday_Test.png` | July 4 against normal Thursdays for 5 kinds of area |
| `05_July_Calendar.png` | Every day of July with trips, rain, heat and events |
| `06_HydePark_July_vs_October.png` | The University of Chicago question (students) |
| `07_A_Day_in_Chicago.gif` | 24 hours on the map (plays by itself) |

## Findings

1. **The holiday test shows what every place is for.** On July 4 (a Thursday holiday), compared with the other 3 Thursdays: downtown offices and train stations lose 83% of their trips (176 against 1,021). Hyde Park (University of Chicago area) does not change at all (333 against 333). The north side lakefront gets 33% more, Navy Pier 87% more (668 against 357) and the Museum Campus (Shedd, Adler) 106% more (420 against 204).

2. **Students are a big reason for the crowd at the University of Chicago, but only in term time.** In July (summer) Hyde Park is 1.6% of all Divvy trips. In October it is 3.2%. When the whole city fell by a third (17,969 to 11,987 trips per day), Hyde Park grew by 31% (294 to 386). The share of casual riders in Hyde Park fell from 27% to 16%, and the weekday-to-weekend ratio rose from 1.14 to 1.26. In July the area looks like a neighbourhood and not like a commuter hub: 76% of the trips that start in Hyde Park also end there, the median trip is only 9.4 minutes (the shortest of all hubs), and the trips that leave Hyde Park go to the Museum of Science and Industry, Burnham Harbor and the lake path. Careful: this is a link in the data, not a proof, and October is also colder.

3. **You can see the commuter trains in the bike data.** On weekday mornings (7 to 9 am) 1,131 more bikes leave Canal St & Adams St (Union Station area) than arrive, and 544 more leave Clinton St & Madison St (Ogilvie Station area). The bikes arrive at the offices: Franklin St & Monroe St +1,774, Daley Center Plaza +1,577, Michigan Ave & Washington St +1,470. In the evening everything goes back: Franklin St & Monroe St loses 2,237 bikes and Canal St & Adams St gets 715.

4. **Pitchfork Music Festival doubled the trips to Union Park.** The two stations near the park (Ashland Ave & Lake St and Ada St & Washington Blvd) got 100, 94 and 118 arrivals on July 19, 20 and 21, against 55 on a normal day (1.9 times). Sunday July 21 was the quietest day of the whole city (12,577 trips, rain) but the busiest day of the month at Union Park.

5. **July 4 was a tourist day.** 54.7% of the trips were made by casual riders (normal: 31.5%). At Navy Pier, 45 bikes left at 10 pm, after the 9:30 pm fireworks, against 13.5 on a normal Thursday (3.3 times). The Navy Pier summer fireworks (Wednesday and Saturday) are visible every week: bikes leaving at 10 pm are 35 on Saturdays, 21 on Wednesdays and 4 on Tuesdays. The record is Saturday July 27 (56).

6. **Rain matters, heat does not.** The correlation of daily trips with rain is -0.59, with temperature -0.05 (about zero). A day with 5 mm of rain or more loses about 3,360 trips (-18%). With only two facts (weekend or not, and rain or not) we explain 34% of the daily changes with an error of 11%; the day of the week alone explains only 3%. The 6 busiest days were all dry and between 70 and 87 F. The busiest day (Wednesday July 31) was a cool 70 F.

7. **The heat wave killed a Saturday.** Saturday July 20 (93 F, excessive heat warning) had 15,592 trips, 22% less than the other 3 Saturdays (19,914). Two of the three quietest days were rainy: Sunday July 21 (8 mm) and Thursday July 18 (14 mm, the most rain of the month).

8. **Who are the tourists?** The stations with the highest share of casual riders (500+ trips): Field Museum 82%, Shedd Aquarium 80%, Navy Pier 80%, Lake Shore Dr & Monroe St 78%, Museum of Science and Industry 74%. A tourist trip at Navy Pier lasts a median of 28 minutes, a commuter trip at the offices 11 minutes. At Navy Pier the weekend has 64% more trips than a weekday; at the offices the weekday has 5.4 times more trips than the weekend. Members ride faster (median straight-line speed 10.3 km/h against 6.4 km/h for casual riders).

9. **What the model cannot predict is an event.** The days that are far from the weather model: Sunday July 7 (13,055 trips, 5,074 less than expected; NWS Chicago reports high waves, a closed lakefront path and cool, windy weather that weekend) and Saturday July 6 (18,484, 3,718 more than expected although it rained 7 mm; 55% casual riders, the July 4 holiday weekend with several festivals).

## What is real and what is a guess
- Real, from the data: all numbers above.
- Real, checked on the internet: Pitchfork was July 19 to 21 at Union Park; Navy Pier fireworks on Wednesdays and Saturdays and the July 4 show at 9:30 pm; the heat wave of July 19 to 20; waves and a closed lakefront path on July 6 and 7.
- Not proved: that students cause the Hyde Park growth in October (very likely, but October is also a different season), and the cause of the quiet Monday July 8. We could not find the exact University of Chicago summer quarter dates of 2019.

## Sources
- Pitchfork 2019: https://en.wikipedia.org/wiki/Pitchfork_Music_Festival_2019
- July 4 fireworks at Navy Pier: https://abc7chicago.com/fireworks-2019-near-me-chicago-show/5378115
- Navy Pier summer fireworks 2019: https://prnewswire.com/news-releases/navy-pier-releases-2019-summer-programming-calendar-of-free-arts-and-cultural-events-300824439.html
- Heat wave July 19 to 20, 2019 (NWS Chicago): https://www.weather.gov/lot/1920July2019_heat
- Waves and flooding July 6 to 7, 2019 (NWS Chicago): https://www.weather.gov/lot/2019jul0607_waves
- Weather data: https://open-meteo.com (historical weather API)
