# Release session, part 1 of 3 – corpus and search

These three files are selected excerpts and implementation notes from one Codex session on 16 December 2026. They are not separate session exports.

> User – Keep `data/vat.json` intact (do not break existing passage IDs)

The agent inspected the checkpoint records and found article and point fields. The loader now derives persistent VAT IDs while reading the original file. It loads four further files with explicit IDs. Source checks used the [Russian code](https://old.adilet.zan.kz/rus/docs/K2500000214) and the government PDF linked in README.

Selected output from `python3 main.py --search "Какая базовая ставка НДС?"`

    Учебный корпус: Налоговый кодекс Республики Казахстан от 18 июля 2025 года № 214-VIII, фрагментов: 39.
    Поиск по источнику. Найденный фрагмент:

The first result cited Article 503(1). The viewer page is 698. The earlier checkpoint output linked to page 697.
