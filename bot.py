"""
Discord Shop Ticket Bot
Guild: 1486857824901271704
"""

import discord
from discord.ext import commands
import asyncio
import os
import re
from datetime import datetime

# ═══════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════

TOKEN          = os.environ.get("DISCORD_TOKEN", "")
GUILD_ID       = 1486857824901271704
BUY_CHANNEL_ID = 1501241805230837870
LOG_CHANNEL_ID = 1501241955655352430
MOD_ROLE_ID    = 1486858900220154000

# ── Seller User IDs ────────────────────────────────────────────
SELLER_NEDSHOT = 757451859848986625
SELLER_KALACS  = 699792433570906215
SELLER_HADI    = 901100058857058354

# ═══════════════════════════════════════════════════════════════
#  PRODUCT → SELLER MAPPING
#
#  Each product maps to the list of seller IDs who will be
#  @mentioned in that product's ticket.
#  To change who sells what, just edit the lists below.
# ═══════════════════════════════════════════════════════════════

PRODUCT_SELLERS = {
    "Netflix Lifetime Shared Account":        [SELLER_HADI, SELLER_KALACS],
    "Netflix Lifetime Private Account":       [SELLER_HADI],
    "HBO Lifetime Shared Account":            [SELLER_KALACS, SELLER_HADI],
    "Disney+ Lifetime Shared Account":        [SELLER_KALACS, SELLER_HADI],
    "NordVPN Lifetime Shared Account":        [SELLER_KALACS,  SELLER_HADI],
    "Crunchyroll Lifetime Shared Account":    [SELLER_KALACS,  SELLER_HADI, SELLER_NEDSHOT],
    "Youtube Premium 1 Year Code":            [SELLER_NEDSHOT],
    "Gemini Pro 3.1+ Google One 5 TB Code":   [SELLER_NEDSHOT],
    "Canva 12 Months Code":                   [SELLER_KALACS,  SELLER_NEDSHOT],
    "Perplexity Pro 12 Months Code":          [SELLER_KALACS],
    "ChatGPT Workspace Invite 1Month":        [SELLER_KALACS],
    "Discord Nitro 3 Months Promo Code":      [SELLER_KALACS],
    "Discord Account with Nitro 3 months":    [SELLER_KALACS],
    "Discord Account w Nitro 1 month":        [SELLER_KALACS],
    "Spotify Lifetime Family Invite":         [SELLER_HADI],
    "Office 365 1Year Family Invite":         [SELLER_KALACS],
}

# Dropdown order follows this list
PRODUCTS = list(PRODUCT_SELLERS.keys())

# ═══════════════════════════════════════════════════════════════
#  BOT SETUP
# ═══════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ═══════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════

def slug(text: str) -> str:
    """Return a Discord-safe lowercase channel name segment."""
    text = re.sub(r'[^\w\s-]', '', text, flags=re.UNICODE)
    text = re.sub(r'\s+', '-', text.strip()).lower()
    return text[:28]

def is_mod(member: discord.Member, guild: discord.Guild) -> bool:
    role = guild.get_role(MOD_ROLE_ID)
    return role is not None and role in member.roles

def get_topic_field(topic: str, key: str) -> str | None:
    """Extract a field value from the channel topic string."""
    for part in topic.split("|"):
        part = part.strip()
        if part.startswith(f"{key}:"):
            return part.split(":", 1)[1].strip()
    return None

def get_seller_mentions(guild: discord.Guild, product: str) -> str:
    """
    Returns a space-separated string of @mentions for the sellers
    assigned to this specific product.
    Falls back to all three sellers if the product is somehow missing.
    """
    seller_ids = PRODUCT_SELLERS.get(
        product, [SELLER_NEDSHOT, SELLER_KALACS, SELLER_HADI]
    )
    mentions = []
    for sid in seller_ids:
        member = guild.get_member(sid)
        if member:
            mentions.append(member.mention)
    return " ".join(mentions) if mentions else "*(no sellers configured)*"

async def send_log(
    guild: discord.Guild,
    action: str,
    channel: discord.TextChannel | None,
    actor: discord.Member,
    *,
    product: str | None = None,
    buyer: discord.Member | None = None,
):
    """
    Send a structured log message to the log channel.
    The backtick line is machine-readable by Make.com.
    """
    lc = guild.get_channel(LOG_CHANNEL_ID)
    if not lc:
        return

    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

    colors = {
        "CREATED":                0x3498DB,
        "CLAIMED":                0x9B59B6,
        "CLOSED_NO_TRANSACTION":  0x95A5A6,
        "SUCCESSFUL_TRANSACTION": 0x2ECC71,
        "REOPENED":               0xF39C12,
        "DELETED":                0xE74C3C,
    }
    labels = {
        "CREATED":                "📋 Ticket Created",
        "CLAIMED":                "🙋 Ticket Claimed",
        "CLOSED_NO_TRANSACTION":  "🔒 Closed – No Transaction",
        "SUCCESSFUL_TRANSACTION": "✅ SUCCESSFUL TRANSACTION – Closed",
        "REOPENED":               "🔓 Ticket Reopened",
        "DELETED":                "🗑️ Ticket Deleted",
    }

    embed = discord.Embed(
        title=labels.get(action, action),
        color=colors.get(action, 0xFFFFFF),
        timestamp=datetime.utcnow(),
    )
    embed.add_field(name="Channel",     value=f"#{channel.name}" if channel else "–", inline=True)
    embed.add_field(name="Actioned by", value=actor.mention,                           inline=True)
    if product:
        embed.add_field(name="Product", value=product,        inline=True)
    if buyer:
        embed.add_field(name="Buyer",   value=buyer.mention,  inline=False)
    embed.set_footer(text=f"Channel ID: {channel.id if channel else '–'}")

    # Machine-readable line for Make.com
    parts = [
        f"ACTION:{action}",
        f"TIME:{ts}",
        f"ACTOR:{actor.name}",
        f"CHANNEL:{channel.name if channel else 'deleted'}",
        f"CHANNEL_ID:{channel.id if channel else 0}",
    ]
    if product:
        parts.append(f"PRODUCT:{product}")
    if buyer:
        parts.append(f"BUYER:{buyer.name}")
        parts.append(f"BUYER_ID:{buyer.id}")

    machine_line = "`" + " | ".join(parts) + "`"
    await lc.send(content=machine_line, embed=embed)

# ═══════════════════════════════════════════════════════════════
#  VIEWS  (Persistent – survive bot restarts)
# ═══════════════════════════════════════════════════════════════

# ── Shop dropdown ──────────────────────────────────────────────

class ProductSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label=p, value=p)
            for p in PRODUCTS
        ]
        super().__init__(
            placeholder="🛒 Select a product...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="shop:product_select",
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await create_ticket(interaction, self.values[0])


class ShopView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(ProductSelect())


# ── Open ticket buttons ────────────────────────────────────────

class OpenTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🙋 Claim Ticket",
        style=discord.ButtonStyle.primary,
        custom_id="ticket:claim",
        row=0,
    )
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_mod(interaction.user, interaction.guild):
            return await interaction.response.send_message(
                "❌ Only moderators can claim a ticket!", ephemeral=True
            )
        button.disabled = True
        button.label = f"✅ Claimed by: {interaction.user.display_name}"
        await interaction.message.edit(view=self)
        await interaction.response.send_message(
            f"✅ {interaction.user.mention} has claimed this ticket."
        )
        topic   = interaction.channel.topic or ""
        product = get_topic_field(topic, "PRODUCT")
        await send_log(
            interaction.guild, "CLAIMED",
            interaction.channel, interaction.user,
            product=product
        )

    @discord.ui.button(
        label="🔒 Close – No Transaction",
        style=discord.ButtonStyle.secondary,
        custom_id="ticket:close_none",
        row=1,
    )
    async def close_none(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_mod(interaction.user, interaction.guild):
            return await interaction.response.send_message(
                "❌ Only moderators can close a ticket!", ephemeral=True
            )
        await close_ticket(interaction, successful=False)

    @discord.ui.button(
        label="✅ Successful Transaction + Close",
        style=discord.ButtonStyle.success,
        custom_id="ticket:close_success",
        row=1,
    )
    async def close_success(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_mod(interaction.user, interaction.guild):
            return await interaction.response.send_message(
                "❌ Only moderators can close a ticket!", ephemeral=True
            )
        await close_ticket(interaction, successful=True)


# ── Closed ticket buttons ──────────────────────────────────────

class ClosedTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🔓 Reopen",
        style=discord.ButtonStyle.primary,
        custom_id="ticket:reopen",
        row=0,
    )
    async def reopen(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_mod(interaction.user, interaction.guild):
            return await interaction.response.send_message(
                "❌ Only moderators can reopen a ticket!", ephemeral=True
            )
        await reopen_ticket(interaction)

    @discord.ui.button(
        label="🗑️ Delete",
        style=discord.ButtonStyle.danger,
        custom_id="ticket:delete",
        row=0,
    )
    async def delete_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_mod(interaction.user, interaction.guild):
            return await interaction.response.send_message(
                "❌ Only moderators can delete a ticket!", ephemeral=True
            )
        await delete_ticket(interaction)


# ═══════════════════════════════════════════════════════════════
#  TICKET LOGIC
# ═══════════════════════════════════════════════════════════════

async def create_ticket(interaction: discord.Interaction, product: str):
    guild    = interaction.guild
    buyer    = interaction.user
    mod_role = guild.get_role(MOD_ROLE_ID)

    # Channel permissions: only the buyer + mods can see the ticket
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        buyer: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        ),
        guild.me: discord.PermissionOverwrite(
            view_channel=True, send_messages=True,
            manage_channels=True, manage_messages=True
        ),
    }
    if mod_role:
        overwrites[mod_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True,
            read_message_history=True, manage_messages=True
        )

    ch_name = f"ticket-{slug(buyer.name)}-{slug(product)}"[:100]
    topic   = f"BUYER:{buyer.id} | PRODUCT:{product}"

    channel = await guild.create_text_channel(
        name=ch_name,
        category=interaction.channel.category,
        overwrites=overwrites,
        topic=topic,
    )

    # Fetch the correct sellers for this specific product
    seller_str = get_seller_mentions(guild, product)

    embed = discord.Embed(
        title="🛒 New Purchase Ticket",
        color=0x2ECC71,
        timestamp=datetime.utcnow(),
    )
    embed.add_field(name="Buyer",   value=buyer.mention,    inline=True)
    embed.add_field(name="Product", value=f"**{product}**", inline=True)
    embed.add_field(name="Sellers", value=seller_str,       inline=False)
    embed.set_footer(text="Moderator: claim this ticket, then close it when done.")

    await channel.send(
        content=f"Welcome {buyer.mention}! | Sellers notified: {seller_str}",
        embed=embed,
        view=OpenTicketView(),
    )

    await interaction.followup.send(
        f"✅ Your ticket has been opened: {channel.mention}", ephemeral=True
    )

    buyer_member = guild.get_member(buyer.id)
    await send_log(guild, "CREATED", channel, buyer, product=product, buyer=buyer_member)


async def close_ticket(interaction: discord.Interaction, successful: bool):
    channel = interaction.channel
    guild   = interaction.guild
    topic   = channel.topic or ""

    product      = get_topic_field(topic, "PRODUCT")
    buyer_id_str = get_topic_field(topic, "BUYER")
    buyer        = None
    if buyer_id_str:
        try:
            buyer = guild.get_member(int(buyer_id_str))
        except ValueError:
            pass

    if buyer:
        await channel.set_permissions(buyer, send_messages=False, view_channel=True)

    prefix   = "done" if successful else "closed"
    base     = channel.name.replace("ticket-", "", 1)
    new_name = f"{prefix}-{base}"[:100]
    await channel.edit(name=new_name)

    status_msg = (
        "✅ **Successful transaction!** Ticket closed."
        if successful
        else "🔒 **Ticket closed.** No transaction took place."
    )
    await interaction.message.edit(view=ClosedTicketView())
    await interaction.response.send_message(status_msg)

    action = "SUCCESSFUL_TRANSACTION" if successful else "CLOSED_NO_TRANSACTION"
    await send_log(guild, action, channel, interaction.user, product=product, buyer=buyer)


async def reopen_ticket(interaction: discord.Interaction):
    channel = interaction.channel
    guild   = interaction.guild
    topic   = channel.topic or ""

    product      = get_topic_field(topic, "PRODUCT")
    buyer_id_str = get_topic_field(topic, "BUYER")
    buyer        = None
    if buyer_id_str:
        try:
            buyer = guild.get_member(int(buyer_id_str))
        except ValueError:
            pass

    if buyer:
        await channel.set_permissions(buyer, send_messages=True, view_channel=True)

    new_name = (
        channel.name
        .replace("done-",   "ticket-", 1)
        .replace("closed-", "ticket-", 1)
    )[:100]
    await channel.edit(name=new_name)

    await interaction.message.edit(view=OpenTicketView())
    await interaction.response.send_message("🔓 Ticket reopened!")
    await send_log(guild, "REOPENED", channel, interaction.user, product=product, buyer=buyer)


async def delete_ticket(interaction: discord.Interaction):
    channel = interaction.channel
    guild   = interaction.guild
    topic   = channel.topic or ""

    product      = get_topic_field(topic, "PRODUCT")
    buyer_id_str = get_topic_field(topic, "BUYER")
    buyer        = None
    if buyer_id_str:
        try:
            buyer = guild.get_member(int(buyer_id_str))
        except ValueError:
            pass

    await send_log(guild, "DELETED", channel, interaction.user, product=product, buyer=buyer)
    await interaction.response.send_message(
        "🗑️ Ticket will be deleted in 3 seconds...", ephemeral=True
    )
    await asyncio.sleep(3)
    await channel.delete()


# ═══════════════════════════════════════════════════════════════
#  COMMANDS
# ═══════════════════════════════════════════════════════════════

@bot.command(name="setup")
@commands.has_permissions(administrator=True)
async def setup_shop(ctx: commands.Context):
    """Post the shop embed in the buy-here channel. Usage: !setup"""
    ch = bot.get_channel(BUY_CHANNEL_ID)
    if not ch:
        return await ctx.send("❌ Cannot find the buy-here channel! Check BUY_CHANNEL_ID.")

    await ch.purge(limit=20)

    embed = discord.Embed(
        title="🛒 Shop",
        description=(
            "Welcome to the shop!\n\n"
            "Select the product you want from the dropdown below.\n"
            "A private ticket channel will be opened for you automatically."
        ),
        color=0x2ECC71,
    )
    embed.set_footer(text="Choose from the dropdown ↓")

    await ch.send(embed=embed, view=ShopView())
    await ctx.send("✅ Shop set up successfully!", delete_after=5)


@bot.command(name="ping")
async def ping(ctx: commands.Context):
    await ctx.send(f"🏓 Pong! Latency: {round(bot.latency * 1000)}ms")


# ═══════════════════════════════════════════════════════════════
#  EVENTS
# ═══════════════════════════════════════════════════════════════

@bot.event
async def on_ready():
    bot.add_view(ShopView())
    bot.add_view(OpenTicketView())
    bot.add_view(ClosedTicketView())
    print(f"✅  Bot online: {bot.user}  (ID: {bot.user.id})")
    print(f"📡  Connected to {len(bot.guilds)} guild(s)")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You do not have permission to use this command!", delete_after=5)
    else:
        print(f"Error: {error}")


# ═══════════════════════════════════════════════════════════════
#  START
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("DISCORD_TOKEN environment variable is not set!")
    bot.run(TOKEN)
