from uuid import UUID

from extralit_server.api.policies.v1.commons import PolicyAction
from extralit_server.models import User


class JobPolicy:
    @classmethod
    async def get(cls, actor: User) -> bool:
        return actor.is_owner or actor.is_admin

    @classmethod
    def manage(cls, workspace_id: UUID) -> PolicyAction:
        """Read or run the workflows and jobs of documents in a workspace."""

        async def is_allowed(actor: User) -> bool:
            return actor.is_owner or (actor.is_admin and await actor.is_member(workspace_id))

        return is_allowed
