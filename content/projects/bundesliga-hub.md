---
title: Can a model win my Kicktipp league?
summary: A hobby project outside my research. A small statistical model predicts Bundesliga scores every matchday, and a website shows the stats behind it.
status: Side project
thumbnail: /media/figures/bundesliga-score-grid.svg
featured: true
order: 10
links:
  - label: Visit the Bundesliga Hub
    url: https://bundesliga-hub-pi.vercel.app
  - label: Code on GitHub
    url: https://github.com/jonathanwientges/kicktipp
blocks:
  - type: text
    body: |
      Do you know the feeling of pure curiosity? Would this *actually* work? It sounds cool, but could I really build it? This little side project is my attempt to find out how far I can get, on my own, in my free time, with the few programming and data skills I've picked up here and there.

      ## What I'm trying

      I want to predict the results of Bundesliga matches, Germany's top football league, using only freely available public data and some maths. Mainly to see how accurate I can get, but maybe also to beat my friends in our little betting pool.

      ## How it works

      For every match, the model combines three estimates of how many goals each team will score:

      - what the betting markets expect,
      - how many good chances both teams have created recently (expected goals),
      - long-term team strength ratings.

      From these, it calculates the probability of every possible result. It then picks the tip that earns the most points on average under Kicktipp's scoring rules: 4 points for the exact score, 3 for the right goal difference, 2 for the right winner.

      Everything runs on its own. Twice a week, the model collects the latest data, makes its predictions and sends me the tips. After each matchday, it checks how well it did. Its settings were tuned on past seasons, always tested on matches it hadn't seen before.

      ## The website

      The Bundesliga Hub grew out of the project. It's a German-language stats site with tables, team and player statistics, match details and a simulation of how the season might end. It updates automatically every week.
  - type: figure
    image: /media/figures/bundesliga-score-grid.svg
    caption: "Illustration with made-up numbers: probabilities of each final score for one match. The model tips the score with the most expected points, which is not always the single most likely result."
---
