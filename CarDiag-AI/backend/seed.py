"""The synopsis rules and the questions used to establish their premises."""

SYSTEMS = [
    "Engine",
    "Electrical",
    "Battery",
    "Cooling",
    "Braking",
    "Transmission",
    "Starting",
    "Performance",
    "Other",
]
FUELS = ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"]
ICE = ["Petrol", "Diesel", "CNG"]
SPARK = ["Petrol", "CNG"]
SAFETY_KEY = "immediate_hazard"
OTHER_KEY = "issue_area"


def symptom(
    key,
    label,
    question,
    options,
    hint="Use an observation you already have. Choose Unknown if you are unsure.",
):
    return dict(key=key, label=label, question=question, options=options, hint=hint)


SYMPTOMS = [
    symptom(
        SAFETY_KEY,
        "Immediate hazard",
        "Have you noticed any immediate danger?",
        [
            "none",
            "brake failure",
            "severe overheating",
            "smoke or fire",
            "strong fuel fumes",
        ],
        "Answer only once safely parked. If more than one applies, select the most urgent.",
    ),
    symptom(
        OTHER_KEY,
        "Issue area",
        "Which area best describes the issue?",
        SYSTEMS[:-1],
        "This narrows the consultation to rules for that area.",
    ),
    symptom(
        "engine_cranks",
        "Engine cranks",
        "Does the engine turn over when you try to start it?",
        ["yes", "no"],
        "Cranking is the repeated turning sound before an engine starts. Use what you already observed.",
    ),
    symptom(
        "engine_starts",
        "Engine starts",
        "Does the engine start and run?",
        ["yes", "no"],
    ),
    symptom(
        "fuel_smell",
        "Fuel smell",
        "Did you notice a fuel smell during the failed start?",
        ["yes", "no"],
        "Do not try another start to check. Strong or persistent fumes need immediate attention.",
    ),
    symptom(
        "dashboard_lights",
        "Dashboard lights",
        "How did the dashboard lights look?",
        ["off", "on", "dim"],
    ),
    symptom(
        "clicking_sound",
        "Clicking on start",
        "Did you hear a clicking sound when starting?",
        ["yes", "no"],
    ),
    symptom(
        "engine_overheats",
        "Engine overheats",
        "Did the temperature warning or gauge indicate overheating?",
        ["yes", "no"],
    ),
    symptom(
        "coolant_level",
        "Coolant level",
        "What is the last known coolant level?",
        ["low", "normal"],
        "Use a previous observation or service reading. Never open a hot cooling system.",
    ),
    symptom(
        "fan_running",
        "Cooling fan running",
        "Was the cooling fan known to be running?",
        ["yes", "no"],
        "Use a prior observation. Keep hands and clothing away from fans.",
    ),
    symptom(
        "battery_voltage",
        "12 V battery voltage",
        "What did the most recent 12 V battery test show?",
        ["low", "normal"],
        "Use an existing test result. You can choose Unknown without testing anything.",
    ),
    symptom(
        "alternator_warning_light",
        "Charging warning light",
        "Was the charging-system warning light on while running?",
        ["on", "off"],
    ),
    symptom(
        "brake_pedal",
        "Brake pedal feel",
        "How did the brake pedal feel?",
        ["spongy", "normal"],
    ),
    symptom(
        "brake_fluid_level",
        "Brake fluid level",
        "What is the last known brake fluid level?",
        ["low", "normal"],
    ),
    symptom(
        "unusual_noise",
        "Unusual noise",
        "What type of noise did you hear?",
        ["squealing", "other", "none"],
    ),
    symptom(
        "noise_source",
        "Noise source",
        "Where did the squealing seem to come from?",
        ["brakes", "elsewhere"],
    ),
    symptom(
        "gear_shifting",
        "Gear shifting",
        "How did the vehicle shift between gears?",
        ["difficult", "normal"],
    ),
    symptom(
        "transmission_fluid_level",
        "Transmission fluid level",
        "What did the last transmission fluid check show?",
        ["low", "normal"],
    ),
    symptom(
        "check_engine_light",
        "Check engine light",
        "Was the check engine light on?",
        ["on", "off"],
    ),
    symptom(
        "engine_performance",
        "Engine performance",
        "Did you notice a loss of engine performance?",
        ["reduced", "normal"],
    ),
    symptom(
        "exhaust_smoke_color",
        "Exhaust smoke",
        "What did the exhaust look like?",
        ["black", "clear", "other"],
    ),
]


def fault(key, name, system, severity, explanation, advice):
    return dict(
        key=key,
        name=name,
        system=system,
        severity=severity,
        explanation=explanation,
        advice=advice,
    )


FAULTS = [
    fault(
        "ignition",
        "Flooded Engine / Faulty Spark Plugs",
        "Engine",
        "Prompt inspection",
        "Cranking with a fuel smell and a failed start is consistent with fuel reaching the engine without reliable ignition.",
        "Avoid repeated start attempts. Have a mechanic inspect the ignition and fuel systems.",
    ),
    fault(
        "battery",
        "Dead / Discharged Battery",
        "Battery",
        "Prompt inspection",
        "Loss of starting power can reflect a discharged battery or an electrical supply problem.",
        "Arrange a 12 V battery load test and inspection of its connections.",
    ),
    fault(
        "starter",
        "Faulty Starter Motor",
        "Starting",
        "Prompt inspection",
        "A click without cranking can point to the starter circuit. Battery condition and connections can produce similar symptoms.",
        "Have the battery, starter motor and supply connections checked together.",
    ),
    fault(
        "coolant",
        "Coolant Leak / Radiator Fault",
        "Cooling",
        "Urgent",
        "Overheating with low coolant points to inadequate cooling. A leak is one possible cause.",
        "Stop as soon as safe, switch off the engine and arrange recovery. Leave the cooling system closed while hot.",
    ),
    fault(
        "fan",
        "Faulty Cooling Fan / Thermostat",
        "Cooling",
        "Urgent",
        "Overheating with a normal coolant level and an inactive fan is consistent with a cooling-control fault.",
        "Stop safely and arrange recovery. Ask a technician to inspect the cooling fan and thermostat.",
    ),
    fault(
        "alternator",
        "Faulty Alternator",
        "Electrical",
        "Prompt inspection",
        "Low battery voltage alongside a charging warning can indicate a charging-system fault.",
        "Arrange a charging-system inspection including the alternator and its connections.",
    ),
    fault(
        "brake_leak",
        "Brake Fluid Leak",
        "Braking",
        "Urgent",
        "A spongy pedal and low brake fluid can indicate a hydraulic leak and reduced braking ability.",
        "Keep the vehicle parked. Arrange a tow and a professional brake inspection.",
    ),
    fault(
        "pads",
        "Worn Brake Pads",
        "Braking",
        "Prompt inspection",
        "Squealing traced to the brakes can be associated with pad wear; inspection is needed to identify the cause.",
        "Arrange a professional brake inspection. If braking ability is reduced, stop safely and arrange a tow.",
    ),
    fault(
        "fluid",
        "Low / Degraded Transmission Fluid",
        "Transmission",
        "Prompt inspection",
        "Difficult shifting with a low fluid reading supports a transmission fluid problem. Fluid degradation requires inspection.",
        "Have the transmission fluid level, condition and possible leaks checked by a technician.",
    ),
    fault(
        "mixture",
        "Rich Air-Fuel Mixture / Faulty Sensor",
        "Performance",
        "Prompt inspection",
        "Black exhaust, reduced performance and a warning light can occur when fuel delivery or engine control is abnormal.",
        "Have a technician inspect fuel delivery and engine sensors and read diagnostic trouble codes.",
    ),
]


def rule(code, categories, fuels, conditions, conclusion, cf, kind="fault"):
    return dict(
        code=code,
        categories=categories,
        fuels=fuels,
        conditions=conditions,
        kind=kind,
        target=conclusion,
        cf=cf,
    )


RULES = [
    rule(
        "R1",
        ["Engine", "Starting"],
        SPARK,
        {"engine_cranks": "yes", "engine_starts": "no", "fuel_smell": "yes"},
        "ignition",
        0.83,
    ),
    rule(
        "R2",
        ["Battery", "Electrical", "Starting", "Engine"],
        ICE,
        {"engine_cranks": "no", "dashboard_lights": "off"},
        "battery",
        0.74,
    ),
    rule(
        "R3",
        ["Starting", "Electrical", "Battery", "Engine"],
        ICE,
        {"engine_cranks": "no", "dashboard_lights": "on", "clicking_sound": "yes"},
        "starter",
        0.70,
    ),
    rule(
        "R4",
        ["Cooling", "Engine"],
        ICE,
        {"engine_overheats": "yes", "coolant_level": "low"},
        "coolant",
        0.82,
    ),
    rule(
        "R5",
        ["Cooling", "Engine"],
        ICE,
        {"engine_overheats": "yes", "coolant_level": "normal", "fan_running": "no"},
        "fan",
        0.72,
    ),
    rule(
        "R6",
        ["Battery", "Electrical"],
        ICE,
        {"battery_voltage": "low", "alternator_warning_light": "on"},
        "alternator",
        0.80,
    ),
    rule(
        "R7",
        ["Braking"],
        FUELS,
        {"brake_pedal": "spongy", "brake_fluid_level": "low"},
        "brake_leak",
        0.82,
    ),
    rule(
        "R8",
        ["Braking"],
        FUELS,
        {"unusual_noise": "squealing", "noise_source": "brakes"},
        "pads",
        0.66,
    ),
    rule(
        "R9",
        ["Transmission"],
        ICE,
        {"gear_shifting": "difficult", "transmission_fluid_level": "low"},
        "fluid",
        0.78,
    ),
    rule(
        "R10",
        ["Performance", "Engine"],
        ICE,
        {
            "check_engine_light": "on",
            "engine_performance": "reduced",
            "exhaust_smoke_color": "black",
        },
        "mixture",
        0.79,
    ),
    rule(
        "I1",
        ["Electrical", "Battery", "Starting"],
        FUELS,
        {"battery_voltage": "low", "dashboard_lights": "dim"},
        "weak_12v_supply",
        0.90,
        "fact",
    ),
    rule(
        "R11",
        ["Electrical", "Battery", "Starting"],
        ICE,
        {"weak_12v_supply": "yes", "clicking_sound": "yes"},
        "battery",
        0.72,
    ),
]
