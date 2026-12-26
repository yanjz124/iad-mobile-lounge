"""The real vehicles, as read from public photos (Flickr and Wikimedia Commons) in December 2026. One line per livery.

Left out because no photo shows them: Plane-Mates 653, 666 and 667, Mobile Lounges 621 and 637.
The default vehicles, Plane-Mate 663 OR and Mobile Lounge 626 G, live in dims.py.
"""
READ = 'Number and code read from photos.'
PM = [(n, c, READ) for n, c in (l.split() for l in '''641 AL
642 DE
643 FL
644 GA
645 HI
646 KS
647 MT
648 NV
649 OK
650 TX
651 UT
652 VT
654 ME
655 NE
656 NJ
657 NY
658 OH
660 VA
661 AZ
662 MD
664 MO
665 WY
668 CO
669 MI
670 IN
671 WI'''.splitlines())]
PM += [('659', 'IL', 'Number and code read from photos. Older photos show the same number with the code AK.')]
PM.sort()

BOTH = 'Number and letter read from photos.'; NUM = 'Number read from photos. The letter follows the fleet pattern, 620 is A and 639 is T.'
# number, letter, red side letter of the newer paint seen, basis
ML = [('620', 'A', True, BOTH), ('622', 'C', True, BOTH), ('623', 'D', True, BOTH), ('624', 'E', True, BOTH), ('625', 'F', True, BOTH), ('627', 'H', True, BOTH), ('628', 'I', False, NUM), ('629', 'J', True, BOTH),
      ('630', 'K', False, BOTH), ('631', 'L', True, BOTH), ('632', 'M', True, BOTH), ('633', 'N', False, BOTH), ('634', 'O', False, BOTH), ('635', 'P', True, BOTH),
      ('636', 'Q', True, BOTH), ('638', 'S', True, BOTH), ('639', 'T', False, BOTH), ('640', 'U', True, BOTH)]

# Where the vehicles that were missing, blurred or inferred in 0.6.0 can be seen. Checked on 2026-12-25.
SOURCES = {
    '645 HI': 'https://live.staticflickr.com/1383/5157309631_015d428c60_b.jpg',
    '659 IL': 'https://finance.yahoo.com/news/reporter-notebook-tarmac-dulles-airport-113000811.html',
    '659 AK (older)': 'https://live.staticflickr.com/4125/5032460269_c73e8aedb7_b.jpg',
    '664 MO': 'https://www.jdavidbuerk.com/blog/2014924-2014-dulles-day-plane-pull-and-5k-10k-on-the-runway',
    '671 WI': 'https://www.istockphoto.com/photo/mobile-lounges-at-dulles-international-airport-gm514563453-48289564',
    '623 D': 'https://www.istockphoto.com/photo/mobile-lounge-at-dulles-international-airport-gm514563463-48289394',
    '631 L and 636 Q': 'https://www.alamy.com/stock-photo/how-to-get-to-dulles-airport.html',
    '640 U': 'https://www.flickr.com/photos/87007653@N04/52968534607/',
    '623 D, red side letter': 'https://www.upi.com/News_Photos/view/upi/45c49111dfd7ff8b45e8906c0e73cd09/Trump-Adminstration-Plans-Major-Overhaul-Of-Washington-Dulles-Airport/',
    '631 L, red side letter': 'https://www.alamy.com/mobile-lounge-vehicles-or-people-mover-are-seen-moving-between-terminals-at-washington-dulles-international-airport-iad-in-dulles-virginia-on-thursday-july-30-2026-president-donald-trump-announced-a-20-billion-plan-to-rebuild-and-renovate-the-airport-that-includes-terminal-expansions-and-an-underground-u-shaped-train-to-move-travelers-between-terminals-eliminating-the-need-for-the-people-movers-which-have-been-in-use-since-1962-photo-by-bonnie-cashupi-image743108868.html',
    '627 H, red side letter': 'https://www.youtube.com/watch?v=YBflxjI-wN0',
    '629 J, red side letter': 'https://www.youtube.com/watch?v=Zg29dxvtccU',
}
