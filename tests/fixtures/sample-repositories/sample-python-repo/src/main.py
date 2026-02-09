"""
Sample Python application demonstrating clean architecture.
"""

import logging
from typing import Protocol
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class User:
    """User entity"""
    id: int
    email: str
    name: str


class UserRepository(Protocol):
    """Repository pattern for user data access"""
    
    def get_by_id(self, user_id: int) -> User:
        """Retrieve user by ID"""
        ...
    
    def save(self, user: User) -> None:
        """Save user to storage"""
        ...


class InMemoryUserRepository:
    """In-memory implementation of UserRepository"""
    
    def __init__(self):
        self._users: dict[int, User] = {}
    
    def get_by_id(self, user_id: int) -> User:
        if user_id not in self._users:
            raise ValueError(f"User {user_id} not found")
        return self._users[user_id]
    
    def save(self, user: User) -> None:
        self._users[user.id] = user
        logger.info(f"Saved user: {user.email}")


class UserService:
    """Service layer for user business logic"""
    
    def __init__(self, repository: UserRepository):
        self._repository = repository
    
    def register_user(self, user_id: int, email: str, name: str) -> User:
        """Register a new user"""
        user = User(id=user_id, email=email, name=name)
        
        try:
            self._repository.save(user)
            logger.info(f"Registered user: {email}")
            return user
        except Exception as e:
            logger.error(f"Failed to register user: {e}")
            raise
    
    def get_user(self, user_id: int) -> User:
        """Retrieve user by ID"""
        try:
            return self._repository.get_by_id(user_id)
        except ValueError:
            logger.warning(f"User {user_id} not found")
            raise


def main():
    """Main application entry point"""
    logger.info("Starting application")
    
    # Dependency injection
    repository = InMemoryUserRepository()
    service = UserService(repository)
    
    # Register users
    user1 = service.register_user(1, "alice@example.com", "Alice")
    user2 = service.register_user(2, "bob@example.com", "Bob")
    
    # Retrieve users
    retrieved = service.get_user(1)
    logger.info(f"Retrieved user: {retrieved.name}")
    
    logger.info("Application completed")


if __name__ == "__main__":
    main()
