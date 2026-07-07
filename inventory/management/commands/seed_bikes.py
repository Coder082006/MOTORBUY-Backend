from django.core.management.base import BaseCommand
from inventory.models import Motorbike, MotorbikeModel


BIKES = [
    # Honda
    {"brand": "Honda", "model_name": "Click 125i", "engine_cc": 125, "bike_type": "automatic", "color": "black", "year": 2025, "price": 245000, "stock": 15, "chassis_prefix": "HCL125"},
    {"brand": "Honda", "model_name": "Click 125i", "engine_cc": 125, "bike_type": "automatic", "color": "white", "year": 2025, "price": 245000, "stock": 12, "chassis_prefix": "HCL125W"},
    {"brand": "Honda", "model_name": "CB 150R", "engine_cc": 150, "bike_type": "manual", "color": "red", "year": 2025, "price": 390000, "stock": 8, "chassis_prefix": "HCB150"},
    {"brand": "Honda", "model_name": "CB 150R", "engine_cc": 150, "bike_type": "manual", "color": "black", "year": 2024, "price": 375000, "stock": 5, "chassis_prefix": "HCB150B"},
    {"brand": "Honda", "model_name": "PCX 160", "engine_cc": 160, "bike_type": "automatic", "color": "blue", "year": 2025, "price": 520000, "stock": 6, "chassis_prefix": "HPCX160"},
    {"brand": "Honda", "model_name": "PCX 160", "engine_cc": 160, "bike_type": "automatic", "color": "silver", "year": 2024, "price": 490000, "stock": 4, "chassis_prefix": "HPCX160S"},
    # Yamaha
    {"brand": "Yamaha", "model_name": "NMAX 155", "engine_cc": 155, "bike_type": "automatic", "color": "blue", "year": 2025, "price": 385000, "stock": 10, "chassis_prefix": "YNM155"},
    {"brand": "Yamaha", "model_name": "NMAX 155", "engine_cc": 155, "bike_type": "automatic", "color": "black", "year": 2025, "price": 385000, "stock": 8, "chassis_prefix": "YNM155B"},
    {"brand": "Yamaha", "model_name": "FZ-S V3", "engine_cc": 149, "bike_type": "manual", "color": "silver", "year": 2025, "price": 410000, "stock": 7, "chassis_prefix": "YFZS149"},
    {"brand": "Yamaha", "model_name": "FZ-S V3", "engine_cc": 149, "bike_type": "manual", "color": "black", "year": 2024, "price": 390000, "stock": 5, "chassis_prefix": "YFZS149B"},
    {"brand": "Yamaha", "model_name": "MT-15", "engine_cc": 155, "bike_type": "manual", "color": "blue", "year": 2025, "price": 480000, "stock": 4, "chassis_prefix": "YMT155"},
    # Bajaj
    {"brand": "Bajaj", "model_name": "Boxer 150", "engine_cc": 150, "bike_type": "semi-automatic", "color": "green", "year": 2025, "price": 225000, "stock": 20, "chassis_prefix": "BBX150"},
    {"brand": "Bajaj", "model_name": "Boxer 150", "engine_cc": 150, "bike_type": "semi-automatic", "color": "black", "year": 2024, "price": 215000, "stock": 14, "chassis_prefix": "BBX150B"},
    {"brand": "Bajaj", "model_name": "Pulsar NS200", "engine_cc": 199, "bike_type": "manual", "color": "red", "year": 2025, "price": 550000, "stock": 6, "chassis_prefix": "BPN200"},
    # TVS
    {"brand": "TVS", "model_name": "Neo NX 110", "engine_cc": 110, "bike_type": "semi-automatic", "color": "red", "year": 2025, "price": 185000, "stock": 18, "chassis_prefix": "TNN110"},
    {"brand": "TVS", "model_name": "Neo NX 110", "engine_cc": 110, "bike_type": "semi-automatic", "color": "blue", "year": 2024, "price": 175000, "stock": 10, "chassis_prefix": "TNN110B"},
    {"brand": "TVS", "model_name": "Apache RTR 160", "engine_cc": 160, "bike_type": "manual", "color": "white", "year": 2025, "price": 420000, "stock": 5, "chassis_prefix": "TAP160"},
    # Suzuki
    {"brand": "Suzuki", "model_name": "Avenis 125", "engine_cc": 125, "bike_type": "automatic", "color": "white", "year": 2025, "price": 265000, "stock": 9, "chassis_prefix": "SAV125"},
    {"brand": "Suzuki", "model_name": "Avenis 125", "engine_cc": 125, "bike_type": "automatic", "color": "black", "year": 2025, "price": 265000, "stock": 7, "chassis_prefix": "SAV125B"},
    {"brand": "Yamaha", "model_name": "Aerox 155", "engine_cc": 155, "bike_type": "automatic", "color": "black", "year": 2025, "price": 420000, "stock": 8, "chassis_prefix": "YAR155"},
    {"brand": "Honda", "model_name": "Adv 160", "engine_cc": 160, "bike_type": "automatic", "color": "green", "year": 2025, "price": 550000, "stock": 4, "chassis_prefix": "HAD160"},
    {"brand": "Suzuki", "model_name": "Burgman Street 125", "engine_cc": 125, "bike_type": "automatic", "color": "blue", "year": 2025, "price": 280000, "stock": 7, "chassis_prefix": "SBG125"},
    {"brand": "Suzuki", "model_name": "GSX-S150", "engine_cc": 150, "bike_type": "manual", "color": "blue", "year": 2024, "price": 380000, "stock": 4, "chassis_prefix": "SGX150"},
    # Hero
    {"brand": "Hero", "model_name": "XPulse 200", "engine_cc": 199, "bike_type": "manual", "color": "white", "year": 2025, "price": 590000, "stock": 6, "chassis_prefix": "HXP200"},
    {"brand": "Hero", "model_name": "XPulse 200", "engine_cc": 199, "bike_type": "manual", "color": "red", "year": 2024, "price": 560000, "stock": 3, "chassis_prefix": "HXP200R"},
    # Kinglion
    {"brand": "Kinglion", "model_name": "KL150Z", "engine_cc": 150, "bike_type": "semi-automatic", "color": "black", "year": 2025, "price": 195000, "stock": 25, "chassis_prefix": "KKL150"},
    {"brand": "Kinglion", "model_name": "KL150Z", "engine_cc": 150, "bike_type": "semi-automatic", "color": "red", "year": 2025, "price": 195000, "stock": 20, "chassis_prefix": "KKL150R"},
    {"brand": "Kinglion", "model_name": "KL200", "engine_cc": 200, "bike_type": "manual", "color": "green", "year": 2024, "price": 250000, "stock": 12, "chassis_prefix": "KKL200"},
    # Sanya
    {"brand": "Sanya", "model_name": "SY150", "engine_cc": 150, "bike_type": "semi-automatic", "color": "blue", "year": 2025, "price": 215000, "stock": 16, "chassis_prefix": "SSY150"},
    {"brand": "Sanya", "model_name": "SY150", "engine_cc": 150, "bike_type": "semi-automatic", "color": "silver", "year": 2024, "price": 205000, "stock": 10, "chassis_prefix": "SSY150S"},
    # Royal Enfield
    {"brand": "Royal Enfield", "model_name": "Hunter 350", "engine_cc": 349, "bike_type": "manual", "color": "black", "year": 2025, "price": 890000, "stock": 5, "chassis_prefix": "REH350"},
    {"brand": "Royal Enfield", "model_name": "Hunter 350", "engine_cc": 349, "bike_type": "manual", "color": "white", "year": 2024, "price": 850000, "stock": 3, "chassis_prefix": "REH350W"},
    # KTM
    {"brand": "KTM", "model_name": "Duke 200", "engine_cc": 199, "bike_type": "manual", "color": "orange", "year": 2025, "price": 720000, "stock": 4, "chassis_prefix": "KTM200"},
]


class Command(BaseCommand):
    help = "Seed the database with sample motorbikes across multiple brands"

    def handle(self, *args, **options):
        created_models = 0
        created_bikes = 0

        for bike_data in BIKES:
            model, was_created = MotorbikeModel.objects.get_or_create(
                brand=bike_data["brand"],
                model_name=bike_data["model_name"],
                engine_cc=bike_data["engine_cc"],
                bike_type=bike_data["bike_type"],
            )
            if was_created:
                created_models += 1

            color = bike_data["color"]
            year = bike_data["year"]
            chassis_number = f"{bike_data['chassis_prefix']}-{year}-{bike_data['stock']}-{color[:2].upper()}"
            engine_number = f"EN{bike_data['chassis_prefix']}{year}{bike_data['stock']}"

            _, bike_created = Motorbike.objects.get_or_create(
                chassis_number=chassis_number,
                defaults={
                    "model": model,
                    "color": color,
                    "year": year,
                    "engine_number": engine_number,
                    "price": bike_data["price"],
                    "stock_quantity": bike_data["stock"],
                    "status": Motorbike.Status.AVAILABLE,
                    "notes": f"{bike_data['brand']} {bike_data['model_name']} - {bike_data['bike_type']}, {bike_data['engine_cc']}cc. Ideal for {'city commuting' if bike_data['bike_type'] == 'automatic' else 'daily use and business' if bike_data['bike_type'] == 'semi-automatic' else 'riders who want full control'}.",
                },
            )
            if bike_created:
                created_bikes += 1

        self.stdout.write(self.style.SUCCESS(f"Created {created_models} new model(s) and {created_bikes} new bike(s)"))
        total_bikes = Motorbike.objects.count()
        total_available = Motorbike.objects.filter(status=Motorbike.Status.AVAILABLE).count()
        self.stdout.write(f"Total bikes in inventory: {total_bikes}")
        self.stdout.write(f"Available: {total_available}")
