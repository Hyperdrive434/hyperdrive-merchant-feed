# Google product category per (custom_label_0, custom_label_1). Checked against Google taxonomy 17 Dec 2026.
# None = keep what the main feed sends.
L1 = {
 ('Wheels','Mag & Alloy Wheels'):6090, ('Wheels','Steel Wheels'):6090, ('Wheels','Wheels - 6 Stud'):6090,
 ('Wheels','Trailer Wheels'):2932, ('Wheels','Wheel / Tyre Packages '):6090,
 ('Atv & Utv Tyres',''):7252, ('Truck & Bus Tyres',''):911,
 ('Audio','Car Amplifiers'):891, ('Audio','Car Speakers'):895, ('Audio','Car Subwoofers'):2833,
 ('Audio','Car Stereos & Head Units'):505766, ('Audio','Dvd / Av Units'):505766, ('Audio','Reverse Cameras'):6968,
 ('Audio','Vehicle Lighting'):3318, ('Audio','Facias & Fitting Kits'):8526, ('Audio','Adaptors, Cables & Connectors'):8526,
 ('Batteries','Batteries'):8231, ('Batteries','Battery Chargers'):7414, ('Batteries','Boosters & Jump Starters'):5068,
 ('Batteries','Battery Terminals, Cables & Accessories'):8231, ('Batteries','Inverters & 12V Power'):5142,
 ('Batteries',' Solar Panels & Accessories'):4714,
 ('Oil & Fluids','Engine Oil'):3044, ('Oil & Fluids','2 & 4-Stroke Oil'):3044, ('Oil & Fluids','Additives'):2770,
 ('Oil & Fluids','Antifreeze & Coolant'):2635, ('Oil & Fluids','Brake & Clutch Fluid'):3051,
 ('Oil & Fluids','Transmission & Power Steering '):2688, ('Oil & Fluids','Grease'):2735,
 ('Car Care','Air Fresheners'):2789, ('Car Care','Glass Care & Cleaning'):2846, ('Car Care','Exterior Car Care'):2643,
 ('Car Care','Wheel, Tyre & Trim Care'):2643, ('Car Care','Seat & Car Covers'):8238, ('Car Care','Floor Mats & Ute Tray Liners'):8232,
 ('Car Care','Gear Knobs, Boots & Pedal Pads'):8142, ('Car Care','Windscreen Wipers'):2534, ('Car Care','Cloths, Towels, Brushes & Sponges'):2894,
 ('Car Care','Degreasers & Engine Bay Cleaning'):2881,
 ('Accessories','Vehicle Lighting'):3318, ('Accessories','Wheel Nuts, Locks & Keys'):2556,
 ('Accessories','Tyre Repair, Inflators & Tyre Sensors'):8261, ('Accessories','Spray Paint & Plasti Dip'):3812,
 ('Accessories','Security'):2768, ('Accessories','Sunglasses'):178,
 ('Safety & Security','Alarms & Accessories'):1802, ('Safety & Security','Parking Sensors'):8234,
 ('Roof Racks & Outdoors','Thule Packages'):6041, ('Roof Racks & Outdoors','Rhino-Rack Packages'):6041,
 ('Roof Racks & Outdoors','Roof Racks - Complete Kits'):6041, ('Roof Racks & Outdoors','Roof Racks - Components'):6454,
 ('Roof Racks & Outdoors','Accessories & Spare Parts'):6454, ('Roof Racks & Outdoors','Trays, Platforms & Mounts'):4240,
 ('Roof Racks & Outdoors','Snow Chains'):2989, ('Roof Racks & Outdoors','Bike Racks & Carriers'):2836,
 ('Roof Racks & Outdoors','Sports Carriers'):6042, ('Roof Racks & Outdoors','Rooftop Tents & Accessories'):5655,
 ('Roof Racks & Outdoors','Awnings & Accessories'):499908, ('Roof Racks & Outdoors','Roof Boxes & Storage'):8237,
 ('Roof Racks & Outdoors','Kids Bicycle Seats'):5842, ('Roof Racks & Outdoors','Outdoor & Camping Accessories'):8237,
 ('Roof Racks & Outdoors','Off-Road Recovery'):8228,
}
def gpc(l0, l1, title, manus=None):
    t = title.lower()
    if l0 == 'Roof Racks & Outdoors':
        if 'rooftop tent' in t or 'roof top tent' in t: return 1022 if 'accessor' not in t else 5655
        if l1 == 'Roof Racks - Components' and manus: return int(manus)  # Manus split bars (6041) vs parts (6454) per product
        if l1 == 'Awnings & Accessories': return 499907 if 'awning' in t and 'bracket' not in t and 'accessor' not in t else 499908
    if (l0, l1) in L1: return L1[(l0, l1)]
    if manus: return int(manus)
    return None
