"""Owner-bound scene picker callbacks on the existing Hermes Telegram adapter."""
import asyncio
from studio import core as c, gallery
from runtime.settings import credentials
from runtime.operation_store import Busy

# Serializes callbacks and their keyboard edits so a slower old edit cannot
# overwrite the newest selection. The OS project lock also excludes controllers.
_callback_lock = asyncio.Lock()


def make_markup(value):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    return InlineKeyboardMarkup([[InlineKeyboardButton(**button) for button in row]
                                 for row in value['inline_keyboard']]) if value else None


def find_project(data):
    token = data.split(':')[1] if ':' in data else ''
    matches = []
    for file in c.PROJECTS.glob('*/state.json'):
        try:
            if c.read(file).get('gallery', {}).get('callback_token') == token:
                matches.append(file.parent/'plan.json')
        except (ValueError, OSError):
            continue
    c.need(len(matches) == 1, 'This gallery is no longer available')
    return matches[0]


async def handle(adapter, update):
    query = update.callback_query
    message = getattr(query, 'message', None)
    user = getattr(query, 'from_user', None)
    chat_id = getattr(message, 'chat_id', None)
    chat_type = str(getattr(getattr(message, 'chat', None), 'type', ''))
    user_id = str(getattr(user, 'id', ''))
    thread = getattr(message, 'message_thread_id', None)
    try:
        owner = credentials().get('TELEGRAM_ALLOWED_USERS', '')
        c.need(owner.isdigit() and user_id == str(chat_id) == owner and chat_type == 'private',
               'Only the bound owner in their private chat can use this gallery')
        c.need(adapter._is_callback_user_authorized(user_id, chat_id=chat_id, chat_type=chat_type,
                    thread_id=str(thread) if thread is not None else None,
                    user_name=getattr(user, 'first_name', None)), 'Telegram owner is not authorized')
        # Gallery sends have no topic id; never route a forwarded/topic control
        # into another session.
        c.need(thread is None, 'Use the original private-chat gallery controls')
        async with _callback_lock:
            result = gallery.callback(find_project(query.data), query.data, owner=owner,
                user_id=user_id, chat_id=chat_id, chat_type=chat_type,
                message_id=getattr(message, 'message_id', None), query_id=query.id)
            try:
                await query.answer(text='Decision received' if result['decision'] else 'Selection updated')
            except Exception:
                pass  # Expired/network-failed acknowledgement must not lose intent.
            try:
                await query.edit_message_reply_markup(reply_markup=make_markup(result['keyboard']))
            except Exception:
                # Failed button edits do not revoke saved intent. Typed replies
                # remain available, and stale revisions fail closed.
                pass
        if result['decision']:
            # The click is an actual owner decision. Route it through the same
            # normalized event dispatcher used by ordinary incoming messages.
            # Do not use the bot-authored control message's from_user identity.
            from gateway.platforms.base import MessageEvent
            source = adapter.build_source(chat_id=owner, chat_type='dm', user_id=user_id,
                user_name=getattr(user, 'full_name', None), message_id=str(message.message_id))
            event = MessageEvent(text=result['decision'], source=source, raw_message=update,
                message_id=str(message.message_id), platform_update_id=getattr(update, 'update_id', None),
                reply_to_message_id=str(message.message_id),
                reply_to_text=f"Scene gallery decision. Project: {result['project']}\nGallery: {result['gallery_id']}")
            try:
                await adapter.handle_message(event)
            except Exception:
                await message.reply_text('Your gallery decision was saved, but the automation could not resume. '
                                         f'Send this in chat to retry: {result["decision"]}')
    except (ValueError, OSError, Busy):
        await query.answer(text='Gallery unavailable or button expired. Use the current gallery; if no buttons work, type Continue or Regenerate scene numbers.', show_alert=True)
