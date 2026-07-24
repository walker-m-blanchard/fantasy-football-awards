# The Greatest Awards Show on Turf

This script extracts data from your ESPN fantasy football league and gives awards based on various statistics.
It uses the ESPN Fantasy API package located [here](https://github.com/cwendt94/espn-api/tree/master) to pull the data 
from ESPN servers.  

Feel free to make award suggestions/name changes, or bug reports.

Place ESPN fantasy league identifiers and award relevant settings in a file named league_id.txt with the following format

"leagueId=  
year=  
espn_s2=  
swid=  
median (True/False: If your league gives wins based on both matchups and weekly medians)=  "

League ID and Year can be found in your ESPN league website address. SWID and ESPN_S2 can be found using the methods 
listed in this [discussion](https://github.com/cwendt94/espn-api/discussions/150) of the API package.