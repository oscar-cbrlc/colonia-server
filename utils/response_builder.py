from sqlalchemy.orm import Session
from model import models
from crud import (
    user_crud, 
    team_crud, 
    obtained_achievements_crud, 
    avatar_item_crud, 
    boost_crud, 
    boost_reward_crud, 
    challenge_crud, 
    active_challenges_crud,
    started_challenges_crud,
    store_offer_crud,
    bundle_crud,
    item_bundle_crud
)
from schema.user_schema import (
    UserResponse,
    UserBaseResponse,
    UserAvatarResponse,
    AvatarUpdateResponse,
    UserStatsResponse,
    UserTeamResponse,
)
from enums.enum_types import (
    TeamRole, 
    UserType, 
    Message_Type, 
    Boost_Type, 
    Achievement_Type, 
    Objective_Type, 
    Difficulty_Type, 
    AvatarItemType, 
    Notification_Type,
    Offer_Type
)
from schema.team_schema import TeamMember
from schema.team_chat_schema import MessageUserResponse, MessageResponse
from schema.boost_schema import BoostResponse
from schema.boost_inventory_schema import BoostInventoryResponse
from schema.achievement_schema import AchievementResponse
from schema.challenge_schema import ChallengeResponse
from schema.active_challenges_schema import ActiveChallengeResponse
from schema.obtained_achievements_schema import AchievementDetails
from schema.avatar_item_schema import AvatarItemResponse
from schema.avatar_inventory_schema import AvatarInventoryResponse
from schema.boost_reward_schema import BoostRewardResponse
from schema.started_challenges_schema import StartedChallengeResponse
from schema.notification_schema import NotificationResponse
from schema.bundle_schema import BundleResponse
from schema.item_bundle_schema import ItemBundleResponse
from schema.store_offer_schema import StoreOfferResponse
from schema.user_training_schema import UserTrainingResponse
from utils.user_leveling_system import get_user_level
from utils.message_encryption_system import decrypt_message
from config import settings

def get_user_data(db: Session, db_user: models.Users):
    """Obtener datos de un usuario para usar en Response"""

    avatar = build_avatar_response(db, db_user)
    user_level = get_user_level(db_user)

    stats = UserStatsResponse(
        user_xp = db_user.user_exp,
        user_level = user_level[0],
        total_distance = db_user.total_distance,
        total_time = db_user.total_time,
        total_attack = db_user.total_attack,
        total_defence = db_user.total_defence,
        territories_captured = db_user.territories_captured
    )

    team = None
    if db_user.user_team is not None:
        db_team = team_crud.get_team_by_id(db, db_user.user_team)
        if db_team:
            team = UserTeamResponse(
                team_id = db_team.team_id,
                team_name = db_team.team_name,
                team_role = TeamRole(db_user.team_role).name,
                team_color = db_team.team_color
            )

    return avatar, stats, team

def get_user_response(db: Session, db_user: models.Users):
    """Construye Response para usuario autentificado."""
    avatar, stats, team = get_user_data(db, db_user)
    user_level = get_user_level(db_user)
    obtained_achievements = get_obtained_achievements_data(db, db_user.user_id)
    locked_achievements = get_locked_achievements_data(db, db_user.user_id)
    achievements = obtained_achievements + locked_achievements

    return UserResponse(
        user_id = db_user.user_id,
        user_name = db_user.user_name,
        email = db_user.email,
        user_type = UserType(db_user.user_type).name,
        coin_amount = db_user.coin_amount,
        avatar = avatar,
        xp_for_next_level = user_level[1],
        stats = stats,
        team = team,
        achievements = achievements
    )

def get_user_base_response(db: Session, db_user: models.Users):
    """Construye Response para usuario."""
    avatar, stats, team = get_user_data(db ,db_user)
    achievements = get_obtained_achievements_data(db, db_user.user_id)

    return UserBaseResponse(
        user_id = db_user.user_id,
        user_name = db_user.user_name,
        avatar = avatar,
        stats = stats,
        team = team,
        achievements = achievements
    )

def build_team_member_response(db: Session, user: models.Users):
    """Obtiene datos de los miembros de un equipo."""
    user_level, _ = get_user_level(user)
    return TeamMember(
        user_id = user.user_id,
        user_name = user.user_name,
        user_thumbnail = user.user_thumbnail,
        avatar = build_avatar_response(db, user),
        team_role = TeamRole(user.team_role).name,
        user_level = user_level,
        user_xp = user.user_exp,
    )

def build_team_data(db: Session, db_team: models.Team, details: bool = False):
    """Obtener los datos completos de un equipo para TeamResponse."""
    data = {
        "team_id": db_team.team_id,
        "team_name": db_team.team_name,
        "team_color": db_team.team_color,
        "is_public": db_team.is_public,
    }

    data["stats"] = team_crud.get_team_stats(db, db_team.team_id)

    if(details):
        data["team_description"] = db_team.team_description
        
        users = user_crud.get_all_team_users(db, db_team.team_id)
        data["members"] = [
            build_team_member_response(db, user)
            for user in users
        ]
    return data
    
def build_chat_message_data(db: Session, db_message: models.TeamChat):
    """Construye Response para mensaje de chat."""
    db_user = user_crud.get_user_by_id(db, db_message.user_id)

    user_role = None
    if db_user.user_team is not None:
        user_role = TeamRole(db_user.team_role).name

    user_data = MessageUserResponse(
        user_id = db_user.user_id,
        user_thumbnail = db_user.user_thumbnail,
        username = db_user.user_name,
        role = user_role
    )

    decrypted_msg = decrypt_message(
        encrypted_message = db_message.chat_message,
        team_id = db_message.team_id,
        user_id = db_message.user_id,
        triggered_by = db_message.triggered_by,
        message_type = db_message.message_type
    )

    user_trigger = None
    if db_message.triggered_by is not None:
        db_user_trigger = user_crud.get_user_by_id(db, db_message.triggered_by)
        user_trigger = db_user_trigger.user_name

    return MessageResponse(
        message_id = db_message.message_id,
        chat_message = decrypted_msg,
        message_date = db_message.message_date,
        message_type = Message_Type(db_message.message_type).name,
        user = user_data,
        user_trigger = user_trigger
    )

def build_boost_response(db_boost: models.Boost):
    """Construye Response para potenciadores"""
    return BoostResponse(
        boost_id = db_boost.boost_id,
        boost_effect = db_boost.boost_effect,
        boost_type = Boost_Type(db_boost.boost_type).name
    )

def build_boost_inventory_response(db_inventory: models.BoostInventory, db_boost: models.Boost):
    """Construye Response para inventario de potenciadores de usuario."""

    return BoostInventoryResponse(
        boost_id = db_inventory.boost_id,
        boost_type = Boost_Type(db_boost.boost_type).name,
        inventory_quantity = db_inventory.boost_amount,
        boost_effect = db_boost.boost_effect
    )

def build_achievement_response(db_achievement: models.Achievement):
    """Contruye Response para logros de usuario."""

    return AchievementResponse(
        achievement_id = db_achievement.achievement_id,
        achievement_name = db_achievement.achievement_name,
        achievement_type = Achievement_Type(db_achievement.achievement_type).name,
        achievement_objective = db_achievement.achievement_objective
    )

def get_achievement_details(db_obtained_achievement: models.ObtainedAchievements, db_achievement: models.Achievement):
    """Obtiene detalles de un logro"""

    adquisition_date = None
    if db_obtained_achievement is not None:
        adquisition_date = db_obtained_achievement.achievement_acquisition_date

    return AchievementDetails(
        achievement_id = db_achievement.achievement_id,
        achievement_name = db_achievement.achievement_name,
        achievement_type = Achievement_Type(db_achievement.achievement_type).name,
        achievement_objective = db_achievement.achievement_objective,
        achievement_acquisition_date = adquisition_date
    )

def get_obtained_achievements_data(db: Session, user_id: int):
    """Obtiene los datos de los logros desbloqueados de un jugador"""
    obtained = obtained_achievements_crud.get_user_achievement_list(db, user_id)

    return  [
        get_achievement_details(obtained_achievement, achievement)
        for obtained_achievement, achievement in obtained
    ]

def get_locked_achievements_data(db: Session, user_id: int):
    """Obtiene los datos de los logros por desbloquear de un jugador"""
    locked = obtained_achievements_crud.get_locked_achievements(db, user_id)

    return [
        get_achievement_details(None, achievement)
        for achievement in locked
    ]

def build_avatar_item_response(db_item: models.AvatarItem):
    """Construye el Response de un item de avatar"""
    return AvatarItemResponse(
        avatar_item_id = db_item.avatar_item_id,
        item_name = db_item.item_name,
        item_type = AvatarItemType(db_item.item_type).name,
        item_image = db_item.item_image,
        item_url = db_item.item_url
    )

def build_avatar_inventory_response(db_inventory: models.AvatarInventory, db_item: models.AvatarItem):
    """Construye el response para un inventario de items de avatar"""
    return AvatarInventoryResponse(
        item = build_avatar_item_response(db_item),
        item_adquisition_date = db_inventory.item_acquisition_date
    )

def build_avatar_response(db: Session, db_user: models.Users):
    """Construye un response para el avatar de un usuario"""
    head_data = None
    neck_data = None
    body_data = None
    footwear_data = None
    if db_user.avatar_head is not None:
        head_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_head)
        head_data = head_item.avatar_item_id

    if db_user.avatar_neck is not None:
        neck_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_neck)
        neck_data = neck_item.avatar_item_id

    if db_user.avatar_body is not None:
        body_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_body)
        body_data = body_item.avatar_item_id

    if db_user.avatar_footwear is not None:
        footwear_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_footwear)
        footwear_data = footwear_item.avatar_item_id

    return UserAvatarResponse(
        user_thumbnail = db_user.user_thumbnail,
        model_url = settings.model_url,
        avatar_head = head_data,
        avatar_neck = neck_data,
        avatar_body = body_data,
        avatar_footwear = footwear_data,
        avatar_color = db_user.avatar_color
    )

def build_avatar_update_response(db: Session, db_user: models.Users):
    """Construye un response para la actualización de avatar de un usuario"""
    head_data = None
    neck_data = None
    body_data = None
    footwear_data = None
    if db_user.avatar_head is not None:
        head_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_head)
        head_data = build_avatar_item_response(head_item)

    if db_user.avatar_neck is not None:
        neck_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_neck)
        neck_data = build_avatar_item_response(neck_item)

    if db_user.avatar_body is not None:
        body_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_body)
        body_data = build_avatar_item_response(body_item)

    if db_user.avatar_footwear is not None:
        footwear_item = avatar_item_crud.get_item_by_id(db, db_user.avatar_footwear)
        footwear_data = build_avatar_item_response(footwear_item)

    return AvatarUpdateResponse(
        user_thumbnail = db_user.user_thumbnail,
        model_url = settings.model_url,
        avatar_head = head_data,
        avatar_neck = neck_data,
        avatar_body = body_data,
        avatar_footwear = footwear_data,
        avatar_color = db_user.avatar_color
    )

def build_boost_reward_response(db: Session, db_challenge: models.Challenge):
    "Construye el Response para los potenciadores de recompensa de un desafio"

    challenge_id = db_challenge.challenge_id
    result = boost_reward_crud.get_boosts_by_challenge_id(db, challenge_id)

    return [
        BoostRewardResponse(
            boost = build_boost_response(boost),
            boost_amount = boost_reward.boost_amount
        )
        for boost_reward, boost in result
    ]

def build_challenge_response(db: Session, db_challenge: models.Challenge):
    """Contruye Response para un desafío."""
    boost_reward = build_boost_reward_response(db, db_challenge)

    item_reward = None
    if db_challenge.avatar_item_id is not None:
        db_avatar_item = avatar_item_crud.get_item_by_id(db, db_challenge.avatar_item_id)
        item_reward = build_avatar_item_response(db_avatar_item)

    challenge_difficulty = db_challenge.challenge_difficulty

    return ChallengeResponse(
        challenge_id = db_challenge.challenge_id,
        challenge_name = db_challenge.challenge_name,
        objective_type = Objective_Type(db_challenge.objective_type).name,
        objective_condition = db_challenge.objective_condition,
        challenge_difficulty = Difficulty_Type(challenge_difficulty).name,
        challenge_xp_reward = settings.challenge_exp_reward[challenge_difficulty - 1],
        boost_reward = boost_reward,
        item_reward = item_reward
    )

def build_active_challenge_response(
        db: Session, 
        db_active_challenge: models.ActiveChallenges
    ):
    """Contruye Response para un desafío activo."""
    challenge_id = db_active_challenge.challenge_id
    db_challenge = challenge_crud.get_challenge_by_id(db, challenge_id)
    
    return ActiveChallengeResponse(
        active_challenge_id = db_active_challenge.active_challenge_id,
        challenge = build_challenge_response(db, db_challenge),
        challenge_start_date = db_active_challenge.challenge_start_date,
        challenge_end_date = db_active_challenge.challenge_end_date
    )

def build_started_challenge_response(
        db: Session, 
        db_started_challenge: models.StartedChallenges, 
        db_active_challenge: models.ActiveChallenges
    ):
    """Contruye Response un desafío iniciado por el jugador"""
    progress = 0
    is_complete = False
    
    if db_started_challenge is not None:
        progress = db_started_challenge.progress
        is_complete = db_started_challenge.is_complete

    if db_active_challenge is None:
            active_challenge_id = db_started_challenge.active_challenge_id
            db_active_challenge = active_challenges_crud.get_active_challenge_by_id(db, active_challenge_id)

    return StartedChallengeResponse(
        active_challenge = build_active_challenge_response(db, db_active_challenge),
        progress = progress,
        is_complete = is_complete
    )

def get_started_challenges_data(db: Session, current_user: models.Users):
    """Obtiene los datos de los desafíos iniciados por el jugador"""
    started = started_challenges_crud.get_user_started_challenges(db, current_user)
    return  [
        build_started_challenge_response(db, started_challenges, active_challenges)
        for started_challenges, active_challenges in started
    ]

def get_active_challenges_data(db: Session, current_user: models.Users):
    """Obtiene los datos de los desafíos activos actualmente"""
    active = started_challenges_crud.get_active_challenges(db, current_user)
    return  [
        build_started_challenge_response(db, None, active_challenges)
        for active_challenges in active
    ]

def get_started_events_data(db: Session, current_user: models.Users):
    """Obtiene los datos de los eventos iniciados por el jugador"""
    started = started_challenges_crud.get_user_started_events(db, current_user)
    return  [
        build_started_challenge_response(db, started_challenges, active_challenges)
        for started_challenges, active_challenges in started
    ]

def get_active_events_data(db: Session, current_user: models.Users):
    """Obtiene los datos de los eventos activos actualmente"""
    active = started_challenges_crud.get_active_events(db, current_user)
    return  [
        build_started_challenge_response(db, None, active_challenges)
        for active_challenges in active
    ]

def build_notification_response(db: Session, db_notification: models.Notification):
    """Construye Response para una notificación."""

    return NotificationResponse(
        notification_id = db_notification.notification_id,
        notification_type = Notification_Type(db_notification.notification_type).name,
        notification_message = db_notification.notification_message,
        notification_date = db_notification.notification_date
    )

def build_bundle_response(db: Session, db_bundle: models.Bundle):
    """Construye Response para un paquete de items de avatar"""

    bundle_info = BundleResponse(
        bundle_id = db_bundle.bundle_id,
        bundle_name = db_bundle.bundle_name,
        bundle_image = db_bundle.bundle_image
    )

    items = item_bundle_crud.get_items_in_bundle(db, db_bundle.bundle_id)
    items_info = [
        build_avatar_item_response(db_item)
        for db_item in items
    ]

    return ItemBundleResponse(
        bundle = bundle_info,
        avatar_items = items_info
    )

def build_store_offer_response(db: Session, db_offer: models.StoreCatalog):
    """Construye Response para una oferta de tienda"""
    offer_name = None
    offer_image = None
    
    item_info = None
    bundle_info = None

    if db_offer.avatar_item_id is not None:
        db_item = avatar_item_crud.get_item_by_id(db, db_offer.avatar_item_id)
        item_info = build_avatar_item_response(db_item)
        offer_name = db_item.item_name
        offer_image = db_item.item_image

    if db_offer.bundle_id is not None:
        db_bundle = bundle_crud.get_bundle_by_id(db, db_offer.bundle_id)
        bundle_info = build_bundle_response(db, db_bundle)
        offer_name = db_bundle.bundle_name
        offer_image = db_bundle.bundle_image

    return StoreOfferResponse(
        offer_id = db_offer.offer_id,
        offer_name = offer_name,
        offer_type = Offer_Type(db_offer.offer_type).name,
        offer_image = offer_image,
        offer_price = db_offer.offer_price,
        avatar_item = item_info,
        bundle = bundle_info
    )

def build_user_training_response(db: Session, db_training: models.UserTraining):
    """Construye el response para un entrenamiento de usuario"""
    boost_data = None
    if db_training.boost_id is not None:
        db_boost = boost_crud.get_boost_by_id(db, db_training.boost_id)
        boost_data = build_boost_response(db_boost)

    return UserTrainingResponse(
        user_id = db_training.user_id,
        training_uuid = db_training.training_uuid,
        training_distance = db_training.training_distance,
        training_time = db_training.training_time,
        seconds_walk = db_training.seconds_walk,
        seconds_run = db_training.seconds_run,
        seconds_bike = db_training.seconds_bike,
        meters_walk = db_training.meters_walk,
        meters_run = db_training.meters_run,
        meters_bike = db_training.meters_bike,
        captured_territories = db_training.captured_territories,
        boost = boost_data,
        training_attack = db_training.training_attack,
        training_defence = db_training.training_defence,
        started_at = db_training.started_at 
    )
