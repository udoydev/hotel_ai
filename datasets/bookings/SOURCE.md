# Real booking dataset: Hotel Booking Demand

File: `hotel_bookings.csv` (not committed to git; re-download with the command below).

- **Original paper:** Nuno Antonio, Ana de Almeida, Luis Nunes (2019). *Hotel booking demand datasets.*
  Data in Brief, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126
- **Downloaded from:** TidyTuesday, 2020-02-11 release
  https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv
- **Downloaded on:** 2026-12-15
- **Size:** 119,390 bookings (79,330 City Hotel, 40,060 Resort Hotel), arrivals July 2015 to August 2017
- **SHA-256:** `7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06`
- **Personal data:** none. The authors anonymised the data; there are no guest names or contact details.
- **Licence:** published as open data with the Data in Brief article. Check the article's licence
  statement yourself and cite the paper in your report.

Re-download (PowerShell, from the project root):

```powershell
curl.exe -L -o datasets\bookings\hotel_bookings.csv https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv
```

Model trained on it:

```powershell
python manage.py train_revenue --csv ..\datasets\bookings\hotel_bookings.csv --hotel "City Hotel" --data-source real
```
