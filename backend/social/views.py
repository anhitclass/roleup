from datetime import timedelta
from urllib.parse import urlencode

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.views import get_profile
from core.i18n import request_lang, tr
from notifications.models import Notification
from notifications.service import notify
from planner.services.timeutils import user_today

from .moderation import check_text
from .models import Block, Cheer, Conversation, Message, Post, Report
from .serializers import message_payload, post_payload, user_card
from .services import CHAT_UNLOCK_STREAK, CHAT_UNLOCK_XP, blocked_ids, chat_unlocked, is_blocked, league_id_for

PAGE_SIZE = 20
STORIES_PER_DAY = 3
MESSAGES_PER_MINUTE = 15
AUTO_HIDE_REPORTS = 3
CHAT_PUSH_COOLDOWN_SECONDS = 60


def _error(code: str, lang: str, http_status: int, **params) -> Response:
    return Response({"detail": tr(code, lang, **params), "code": code}, status=http_status)


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _visible_posts(user):
    return Post.objects.filter(is_hidden=False).exclude(user_id__in=blocked_ids(user))


# ---------------- Home feed ----------------


class FeedView(APIView):
    def get(self, request):
        lang = request_lang(request)
        posts = _visible_posts(request.user).select_related("user__profile__persona").annotate(cheer_total=Count("cheers"))
        before = _as_int(request.query_params.get("before"))
        if before:
            posts = posts.filter(id__lt=before)
        page = list(posts.order_by("-id")[:PAGE_SIZE])
        cheered = set(Cheer.objects.filter(user=request.user, post__in=page).values_list("post_id", flat=True))
        return Response(
            {
                "posts": [post_payload(p, request.user, lang, p.cheer_total, p.id in cheered) for p in page],
                "next_before": page[-1].id if len(page) == PAGE_SIZE else None,
            }
        )

    def post(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        if not profile.onboarding_complete:
            return _error("onboarding_first", lang, status.HTTP_400_BAD_REQUEST)
        text = str(request.data.get("text", "")).strip()
        tag = request.data.get("tag", Post.Tag.WIN)
        if tag not in Post.Tag.values:
            tag = Post.Tag.OTHER
        if not 3 <= len(text) <= 500:
            return _error("post_length", lang, status.HTTP_400_BAD_REQUEST)
        problem = check_text(text)
        if problem:
            return _error(problem, lang, status.HTTP_400_BAD_REQUEST)
        since = timezone.now() - timedelta(days=1)
        if Post.objects.filter(user=request.user, kind=Post.Kind.STORY, created_at__gte=since).count() >= STORIES_PER_DAY:
            return _error("post_limit", lang, status.HTTP_429_TOO_MANY_REQUESTS)
        post = Post.objects.create(user=request.user, kind=Post.Kind.STORY, tag=tag, text=text)
        return Response(post_payload(post, request.user, lang, 0, False), status=status.HTTP_201_CREATED)


class PostDetailView(APIView):
    def delete(self, request, pk):
        deleted, _ = Post.objects.filter(pk=pk, user=request.user).delete()
        if not deleted:
            return _error("post_not_found", request_lang(request), status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CheerView(APIView):
    def post(self, request, pk):
        post = _visible_posts(request.user).filter(pk=pk).first()
        if post is None:
            return _error("post_not_found", request_lang(request), status.HTTP_404_NOT_FOUND)
        cheer, created = Cheer.objects.get_or_create(post=post, user=request.user)
        if not created:
            cheer.delete()
        elif post.user_id != request.user.id:
            # Ek post par 30 minute me ek hi push; baaki cheers sirf inbox me
            recent = Notification.objects.filter(
                user_id=post.user_id, kind="post_cheer", data__post_id=post.id,
                created_at__gte=timezone.now() - timedelta(minutes=30),
            ).exists()
            notify(post.user, "social", "post_cheer", {"name": request.user.username}, url="/", data={"post_id": post.id},
                   push=not recent, dedupe_key=f"cheer:{post.id}:{request.user.id}")
        return Response({"cheers": post.cheers.count(), "cheered": created})


class ReportPostView(APIView):
    def post(self, request, pk):
        lang = request_lang(request)
        post = Post.objects.filter(pk=pk).select_related("user").first()
        if post is None:
            return _error("post_not_found", lang, status.HTTP_404_NOT_FOUND)
        if post.user_id == request.user.id:
            return _error("report_own", lang, status.HTTP_400_BAD_REQUEST)
        reason = request.data.get("reason")
        if reason not in Report.Reason.values:
            return _error("report_invalid", lang, status.HTTP_400_BAD_REQUEST)
        Report.objects.get_or_create(
            reporter=request.user,
            post=post,
            defaults={"reported_user": post.user, "reason": reason, "content": post.text[:500]},
        )
        if Report.objects.filter(post=post).values("reporter").distinct().count() >= AUTO_HIDE_REPORTS and not post.is_hidden:
            Post.objects.filter(pk=post.pk).update(is_hidden=True)  # admin review tak chhupi rahegi
            notify(post.user, "social", "post_hidden", url="/", dedupe_key=f"post-hidden:{post.pk}")
        return Response({"detail": tr("report_thanks", lang)}, status=status.HTTP_201_CREATED)


class BlockView(APIView):
    def post(self, request, username):
        lang = request_lang(request)
        target = User.objects.filter(username__iexact=username).first()
        if target is None:
            return _error("user_not_found", lang, status.HTTP_404_NOT_FOUND)
        if target.id == request.user.id:
            return _error("block_self", lang, status.HTTP_400_BAD_REQUEST)
        Block.objects.get_or_create(blocker=request.user, blocked=target)
        return Response({"detail": tr("blocked_done", lang, name=target.username)}, status=status.HTTP_201_CREATED)

    def delete(self, request, username):
        lang = request_lang(request)
        target = User.objects.filter(username__iexact=username).first()
        if target is None:
            return _error("user_not_found", lang, status.HTTP_404_NOT_FOUND)
        Block.objects.filter(blocker=request.user, blocked=target).delete()
        return Response({"detail": tr("unblocked_done", lang, name=target.username)})


# ---------------- Competitor chat ----------------


def _chat_status(profile, today) -> dict:
    return {
        "unlocked": chat_unlocked(profile, today),
        "streak": profile.effective_streak(today),
        "xp": profile.total_xp,
        "need_streak": CHAT_UNLOCK_STREAK,
        "need_xp": CHAT_UNLOCK_XP,
    }


def _my_conversation(user, pk):
    return (
        Conversation.objects.filter(Q(user_a=user) | Q(user_b=user), pk=pk)
        .select_related("user_a__profile__persona", "user_b__profile__persona")
        .first()
    )


def _conversation_payload(conversation, me, lang) -> dict:
    other = conversation.other(me)
    last_read = conversation.a_last_read if me.id == conversation.user_a_id else conversation.b_last_read
    last = conversation.messages.order_by("-id").first()
    return {
        "id": conversation.id,
        "other": user_card(other, lang),
        "last_message": message_payload(last, me) if last else None,
        "unread": conversation.messages.filter(id__gt=last_read).exclude(sender=me).count(),
    }


def _can_chat_now(me, profile, today, lang):
    if profile.solo_mode:
        return _error("chat_solo", lang, status.HTTP_403_FORBIDDEN)
    if not chat_unlocked(profile, today):
        return _error("chat_locked", lang, status.HTTP_403_FORBIDDEN, streak=CHAT_UNLOCK_STREAK, xp=CHAT_UNLOCK_XP)
    return None


class ChatStatusView(APIView):
    def get(self, request):
        profile = get_profile(request.user)
        return Response(_chat_status(profile, user_today(profile)))


class ConversationsView(APIView):
    def get(self, request):
        lang = request_lang(request)
        hidden = blocked_ids(request.user)
        conversations = (
            Conversation.objects.filter(Q(user_a=request.user) | Q(user_b=request.user))
            .select_related("user_a__profile__persona", "user_b__profile__persona")
            .order_by("-updated_at")
        )
        return Response(
            [
                _conversation_payload(c, request.user, lang)
                for c in conversations
                if c.other(request.user).id not in hidden
            ]
        )

    def post(self, request):
        """Competitor se chat shuru: dono ki chat unlocked ho, dono ek hi league me hon, koi block na ho."""
        lang = request_lang(request)
        me = request.user
        profile = get_profile(me)
        today = user_today(profile)
        blocked = _can_chat_now(me, profile, today, lang)
        if blocked:
            return blocked
        other = User.objects.filter(username__iexact=str(request.data.get("username", "")).strip()).first()
        if other is None or other.id == me.id:
            return _error("user_not_found", lang, status.HTTP_404_NOT_FOUND)
        if is_blocked(me, other):
            return _error("chat_blocked", lang, status.HTTP_403_FORBIDDEN)
        other_profile = get_profile(other)
        if other_profile.solo_mode or not chat_unlocked(other_profile, today):
            return _error("chat_other_locked", lang, status.HTTP_403_FORBIDDEN, name=other.username)

        user_a, user_b = (me, other) if me.id < other.id else (other, me)
        existing = Conversation.objects.filter(user_a=user_a, user_b=user_b).first()
        if existing:
            return Response(_conversation_payload(existing, me, lang))
        my_league = league_id_for(me, today)
        if my_league is None or my_league != league_id_for(other, today):
            return _error("chat_not_competitor", lang, status.HTTP_403_FORBIDDEN)
        conversation = Conversation.objects.create(user_a=user_a, user_b=user_b)
        return Response(_conversation_payload(conversation, me, lang), status=status.HTTP_201_CREATED)


class MessagesView(APIView):
    def get(self, request, pk):
        lang = request_lang(request)
        conversation = _my_conversation(request.user, pk)
        if conversation is None:
            return _error("chat_not_found", lang, status.HTTP_404_NOT_FOUND)
        if is_blocked(request.user, conversation.other(request.user)):
            return _error("chat_blocked", lang, status.HTTP_403_FORBIDDEN)
        after = _as_int(request.query_params.get("after"))
        messages = conversation.messages.all()
        if after:
            items = list(messages.filter(id__gt=after).order_by("id")[:100])
        else:
            items = list(messages.order_by("-id")[:50])[::-1]
        if items:
            field = "a_last_read" if request.user.id == conversation.user_a_id else "b_last_read"
            Conversation.objects.filter(pk=conversation.pk).update(**{field: items[-1].id})
        return Response([message_payload(m, request.user) for m in items])

    def post(self, request, pk):
        lang = request_lang(request)
        me = request.user
        conversation = _my_conversation(me, pk)
        if conversation is None:
            return _error("chat_not_found", lang, status.HTTP_404_NOT_FOUND)
        profile = get_profile(me)
        blocked = _can_chat_now(me, profile, user_today(profile), lang)
        if blocked:
            return blocked
        if is_blocked(me, conversation.other(me)):
            return _error("chat_blocked", lang, status.HTTP_403_FORBIDDEN)
        text = str(request.data.get("text", "")).strip()
        if not 1 <= len(text) <= 500:
            return _error("message_length", lang, status.HTTP_400_BAD_REQUEST)
        problem = check_text(text)
        if problem:
            return _error(problem, lang, status.HTTP_400_BAD_REQUEST)
        recent = Message.objects.filter(sender=me, created_at__gte=timezone.now() - timedelta(minutes=1)).count()
        if recent >= MESSAGES_PER_MINUTE:
            return _error("chat_too_fast", lang, status.HTTP_429_TOO_MANY_REQUESTS)
        message = Message.objects.create(conversation=conversation, sender=me, text=text)
        field = "a_last_read" if me.id == conversation.user_a_id else "b_last_read"
        setattr(conversation, field, message.id)
        conversation.save(update_fields=[field, "updated_at"])
        _push_chat(me, profile, conversation, text)
        return Response(message_payload(message, me), status=status.HTTP_201_CREATED)


def _push_chat(me, profile, conversation, text) -> None:
    """Saamne wale ko push. Ek chat se 1 minute me ek hi push, taaki phone baar baar na baje."""
    other = conversation.other(me)
    since = timezone.now() - timedelta(seconds=CHAT_PUSH_COOLDOWN_SECONDS)
    if Notification.objects.filter(user=other, kind="chat_message", data__conversation_id=conversation.id, created_at__gte=since).exists():
        return
    persona = profile.persona
    params = {"name": me.username, "emoji": persona.emoji if persona else "🙂", "color": persona.color if persona else "#1D2B64"}
    notify(other, "chat", "chat_message", {"name": me.username, "text": text[:140]},
           url=f"/chat/{conversation.id}?{urlencode(params)}", inbox=False, data={"conversation_id": conversation.id})


class ReportMessageView(APIView):
    def post(self, request, pk):
        lang = request_lang(request)
        message = Message.objects.select_related("conversation", "sender").filter(pk=pk).first()
        if message is None or not message.conversation.includes(request.user):
            return _error("chat_not_found", lang, status.HTTP_404_NOT_FOUND)
        if message.sender_id == request.user.id:
            return _error("report_own", lang, status.HTTP_400_BAD_REQUEST)
        reason = request.data.get("reason")
        if reason not in Report.Reason.values:
            return _error("report_invalid", lang, status.HTTP_400_BAD_REQUEST)
        Report.objects.get_or_create(
            reporter=request.user,
            message=message,
            defaults={"reported_user": message.sender, "reason": reason, "content": message.text},
        )
        return Response({"detail": tr("report_thanks", lang)}, status=status.HTTP_201_CREATED)
