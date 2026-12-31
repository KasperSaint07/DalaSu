"""Build reusable, stateless services once per application lifetime."""
from dataclasses import dataclass

from psycopg_pool import ConnectionPool

from backend.config import Settings
from backend.repositories.crop_repository import CropRepository
from backend.repositories.database_health_repository import DatabaseHealthRepository
from backend.repositories.field_repository import FieldRepository
from backend.repositories.planting_repository import PlantingRepository
from backend.repositories.user_repository import UserRepository
from backend.services.auth_service import AuthService
from backend.services.clock import Clock, utc_now
from backend.services.crop_service import CropService
from backend.services.field_service import FieldService
from backend.services.health_check_service import HealthCheckService
from backend.services.password_hasher import PasswordHasher
from backend.services.planting_service import PlantingService
from backend.services.token_service import TokenService
from backend.services.user_service import UserService


@dataclass(frozen=True)
class ServiceContainer:
    health_check_service: HealthCheckService
    auth_service: AuthService
    user_service: UserService
    crop_service: CropService
    field_service: FieldService
    planting_service: PlantingService


def create_token_service(settings: Settings) -> TokenService:
    if settings.jwt_secret_key is None:
        raise RuntimeError("DALASU_JWT_SECRET_KEY must be set (at least 32 characters)")
    return TokenService(settings.jwt_secret_key.get_secret_value(), settings.jwt_algorithm,
                        settings.access_token_expire_minutes)


def create_service_container(pool: ConnectionPool, settings: Settings,
                             clock: Clock = utc_now) -> ServiceContainer:
    users = UserRepository(pool)
    return ServiceContainer(
        health_check_service=HealthCheckService(DatabaseHealthRepository(pool)),
        auth_service=AuthService(users, PasswordHasher(), create_token_service(settings)),
        user_service=UserService(users),
        crop_service=CropService(CropRepository(pool)),
        field_service=FieldService(FieldRepository(pool), clock),
        planting_service=PlantingService(PlantingRepository(pool), clock),
    )
