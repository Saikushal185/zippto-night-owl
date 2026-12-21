select countif(band='Night') as nights, count(*) as deliveries,
       100.0*countif(band='Night')/count(*) as night_pct
from post;
