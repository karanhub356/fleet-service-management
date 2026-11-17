

from datetime import date

from models import Car, Truck, Customer, ServiceRecord, StandardService, PremiumService
import database as db


def demo_polymorphism(objects):
    print("\n--- Polymorphism: same call, different behavior ---")
    for obj in objects:
        print(obj.notify("Your service reminder is ready."))


def demo_encapsulation(car: Car):
    print("\n--- Encapsulation: mileage can't be abused ---")
    print(f"Current mileage: {car.mileage}")
    try:
        car.add_mileage(-500)  # should raise
    except ValueError as e:
        print(f"Rejected as expected: {e}")
    car.add_mileage(500)
    print(f"Mileage after valid update: {car.mileage}")


def demo_inheritance_and_intervals(car: Car, truck: Truck):
    print("\n--- Inheritance: interval logic genuinely differs ---")
    print(f"{car} -> service every {car.service_interval_miles()} miles")
    print(f"{truck} -> service every {truck.service_interval_miles()} miles "
          f"(payload {truck.payload_capacity_kg}kg)")


def demo_strategy(base_cost: float = 2000.0):
    print("\n--- Strategy pattern: pluggable pricing ---")
    for strategy in (StandardService(), PremiumService()):
        print(f"{strategy.label()}: base {base_cost} -> {strategy.compute_cost(base_cost):.2f}")


def demo_database():
    print("\n--- SQLite: real schema, real join query ---")
    db.init_db()
    db.upsert_vehicle("V1", "Car", "Sedan X", mileage=8200)
    db.upsert_vehicle("V2", "Truck", "Hauler Z", mileage=5100, payload_capacity_kg=2000.0)
    db.add_technician("T1", "R. Kumar")
    db.add_technician("T2", "S. Iyer")
    db.insert_service_record("V1", "T1", "2025-01-15", "Oil Change", 1500.0, 0)
    db.insert_service_record("V2", "T2", "2025-03-01", "Brake Check", 3000.0, 100)

    print("Overdue vehicles (mileage-since-service >= interval):")
    for row in db.get_overdue_vehicles():
        print(dict(row))

    print("Technician workload:")
    for row in db.get_technician_workload():
        print(dict(row))


def main():
    car = Car("V1", "Sedan X", initial_mileage=0)
    truck = Truck("V2", "Hauler Z", payload_capacity_kg=2000.0, initial_mileage=5000)
    customer = Customer("C1", "Karan M", "mkaran030506@gmail.com")

    # Service happened at mileage 0 (day one), then the car has since been
    # driven up to 7700 -- this ordering matters: record_service() before
    # add_mileage() mirrors how it'd actually happen in the real world.
    car.record_service(
        ServiceRecord(date(2025, 1, 15), "Oil Change", 1500.0, "R. Kumar", 0)
    )
    car.add_mileage(7700)

    demo_inheritance_and_intervals(car, truck)
    demo_encapsulation(car)
    demo_polymorphism([car, truck, customer])
    demo_strategy()
    demo_database()


if __name__ == "__main__":
    main()
