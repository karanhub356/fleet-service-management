"""
Core domain models for the Fleet Service Management System.

Design intent (be ready to defend every one of these choices in an interview):
- Vehicle is an abstract base -> Car / Truck subclasses override service-interval
  logic because different vehicle types genuinely behave differently in the
  real world. This is INHERITANCE used because behavior differs, not just to
  demonstrate the keyword.
- Mileage is private and only mutated through record_service() /
  add_mileage() so we can enforce invariants (mileage never decreases,
  never negative). This is ENCAPSULATION with an actual reason.
- Notifiable is a small interface both Vehicle and Customer implement.
  Calling .notify() over a mixed list of objects is POLYMORPHISM you can
  point to directly instead of describing abstractly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


class Notifiable(ABC):
    """Interface for anything that can receive a notification.

    Implemented by both Vehicle and Customer so a single notify_all()
    routine can operate polymorphically over a mixed list of objects.
    """

    @abstractmethod
    def notify(self, message: str) -> str:
        """Return the notification text this object would send/display."""
        raise NotImplementedError


@dataclass
class ServiceRecord:
    """A single service event. Vehicle HAS-A list of these (composition,
    deliberately not inheritance -- a service record is not a kind of
    vehicle, it's something that happened to one)."""

    date: date
    service_type: str
    cost: float
    technician: str
    mileage_at_service: int


class Vehicle(Notifiable):
    """Abstract base. Never instantiate directly -- if this were
    instantiable on its own, there'd be no meaningful 'service interval'
    to enforce, which is exactly why it's abstract."""

    def __init__(self, vehicle_id: str, model: str, initial_mileage: int = 0):
        self.vehicle_id = vehicle_id
        self.model = model
        self._mileage = initial_mileage          # private: no direct writes
        self._service_history: list[ServiceRecord] = []

    # ---- encapsulated mileage handling ----
    @property
    def mileage(self) -> int:
        return self._mileage

    def add_mileage(self, delta: int) -> None:
        if delta < 0:
            raise ValueError("Mileage cannot decrease.")
        self._mileage += delta

    def record_service(self, record: ServiceRecord) -> None:
        if record.mileage_at_service < self._mileage:
            raise ValueError(
                "Service record mileage cannot be behind current odometer."
            )
        self._service_history.append(record)
        self._mileage = record.mileage_at_service

    @property
    def service_history(self) -> list[ServiceRecord]:
        return list(self._service_history)  # copy out, don't leak internal list

    def miles_since_last_service(self) -> int:
        if not self._service_history:
            return self._mileage
        return self._mileage - self._service_history[-1].mileage_at_service

    # ---- behavior that MUST differ per subclass ----
    @abstractmethod
    def service_interval_miles(self) -> int:
        """Miles between required services. Differs by vehicle type --
        this is the actual reason Car/Truck are subclasses and not a
        'vehicle_type' string field on one class."""
        raise NotImplementedError

    def is_overdue_for_service(self) -> bool:
        return self.miles_since_last_service() >= self.service_interval_miles()

    def notify(self, message: str) -> str:
        return f"[Vehicle {self.vehicle_id} - {self.model}] {message}"

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.vehicle_id} mileage={self._mileage}>"


class Car(Vehicle):
    def service_interval_miles(self) -> int:
        return 8000


class Truck(Vehicle):
    """Trucks service more frequently -- real-world justified difference,
    not an arbitrary one. Ask yourself: if someone asked 'why not just an
    if-statement on a type field', this is the answer -- Truck can grow
    truck-specific fields/behavior later (e.g., payload_capacity) without
    touching Car at all. That's the actual argument for inheritance here."""

    def __init__(self, vehicle_id: str, model: str, payload_capacity_kg: float,
                 initial_mileage: int = 0):
        super().__init__(vehicle_id, model, initial_mileage)
        self.payload_capacity_kg = payload_capacity_kg

    def service_interval_miles(self) -> int:
        return 5000


@dataclass
class Customer(Notifiable):
    customer_id: str
    name: str
    email: str

    def notify(self, message: str) -> str:
        return f"[Customer {self.name} <{self.email}>] {message}"


# ---- Strategy pattern: pluggable service pricing/behavior ----
class ServiceStrategy(ABC):
    """Abstraction: different service tiers compute cost/duration
    differently. New tiers can be added without touching existing code
    (open/closed principle) -- have this sentence ready, they ask it."""

    @abstractmethod
    def compute_cost(self, base_cost: float) -> float:
        raise NotImplementedError

    @abstractmethod
    def label(self) -> str:
        raise NotImplementedError


class StandardService(ServiceStrategy):
    def compute_cost(self, base_cost: float) -> float:
        return base_cost

    def label(self) -> str:
        return "Standard"


class PremiumService(ServiceStrategy):
    """Premium adds a flat inspection fee and 15% priority surcharge."""

    INSPECTION_FEE = 500.0

    def compute_cost(self, base_cost: float) -> float:
        return base_cost * 1.15 + self.INSPECTION_FEE

    def label(self) -> str:
        return "Premium"
