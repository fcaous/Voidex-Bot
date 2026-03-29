# bot.py
# pip install -U discord.py

import discord
from discord.ext import commands
from datetime import datetime, timezone

TOKEN = "MTQ4NzA5Mjk5NzE2NTE1NDUyNQ.GbjWQp.5nWspLBSS3SIZxd9zsR2rDY-XQmjqEiWl1ZcnE"
REVIEW_CHANNEL_ID = 1487091576130900218

intents = discord.Intents.default()
intents.message_content = True
intents.members = True  # helpful for member lookup

bot = commands.Bot(command_prefix=".", intents=intents)


def can_review(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        return False
    return (
        interaction.user.guild_permissions.administrator
        or interaction.user.guild_permissions.manage_guild
        or interaction.user.id == interaction.guild.owner_id
    )


async def get_review_channel(guild: discord.Guild) -> discord.TextChannel:
    channel = guild.get_channel(REVIEW_CHANNEL_ID)
    if channel is None:
        channel = await bot.fetch_channel(REVIEW_CHANNEL_ID)
    return channel


class ApplicationModal(discord.ui.Modal, title="F2P Clan Application"):
    roblox_username = discord.ui.TextInput(
        label="Roblox username",
        placeholder="Your Roblox username",
        max_length=100,
    )

    team_picture = discord.ui.TextInput(
        label="Team picture URL",
        placeholder="Paste a link to a picture of your team",
        required=False,
        max_length=300,
    )

    rebirths = discord.ui.TextInput(
        label="Rebirths",
        placeholder="How many rebirths do you have?",
        max_length=50,
    )

    why_good = discord.ui.TextInput(
        label="Why would you be good to apply?",
        style=discord.TextStyle.paragraph,
        placeholder="Explain why you should be accepted",
        max_length=1000,
    )

    async def on_submit(self, interaction: discord.Interaction):
        review_channel = await get_review_channel(interaction.guild)

        embed = discord.Embed(
            title="New F2P Clan Application",
            color=discord.Color.blurple(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(
            name="Applicant",
            value=f"{interaction.user.mention}\n`{interaction.user}`\n`{interaction.user.id}`",
            inline=False,
        )
        embed.add_field(name="Roblox Username", value=str(self.roblox_username), inline=False)
        embed.add_field(
            name="Team Picture",
            value=str(self.team_picture) if str(self.team_picture).strip() else "Not provided",
            inline=False,
        )
        embed.add_field(name="Rebirths", value=str(self.rebirths), inline=False)
        embed.add_field(name="Why they should join", value=str(self.why_good), inline=False)

        view = ReviewView(applicant_id=interaction.user.id)

        msg = await review_channel.send(embed=embed, view=view)
        view.message = msg

        await interaction.response.send_message(
            "Your application has been sent.", ephemeral=True
        )


class ReviewView(discord.ui.View):
    def __init__(self, applicant_id: int):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id
        self.processed = False
        self.message: discord.Message | None = None

    async def _finalize(
        self,
        interaction: discord.Interaction,
        approved: bool,
        dm_text: str,
    ):
        if self.processed:
            await interaction.response.send_message("This application was already handled.", ephemeral=True)
            return

        if not can_review(interaction):
            await interaction.response.send_message(
                "You do not have permission to review applications.",
                ephemeral=True,
            )
            return

        self.processed = True

        # Disable buttons after action
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

        old_embed = interaction.message.embeds[0] if interaction.message.embeds else discord.Embed(title="Application")
        new_embed = discord.Embed.from_dict(old_embed.to_dict())

        new_embed.color = discord.Color.green() if approved else discord.Color.red()
        new_embed.add_field(
            name="Result",
            value=f"{'Approved' if approved else 'Declined'} by {interaction.user.mention}",
            inline=False,
        )

        try:
            applicant = await bot.fetch_user(self.applicant_id)
            await applicant.send(dm_text)
            dm_status = "DM sent."
        except discord.Forbidden:
            dm_status = "Could not DM the applicant."
        except discord.NotFound:
            dm_status = "Applicant not found."
        except discord.HTTPException:
            dm_status = "Failed to send DM."

        new_embed.set_footer(text=dm_status)

        await interaction.response.edit_message(embed=new_embed, view=self)

    @discord.ui.button(label="Approve", style=discord.ButtonStyle.success)
    async def approve_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        await self._finalize(
            interaction,
            approved=True,
            dm_text="The owner has invited you to his clan.",
        )

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        await self._finalize(
            interaction,
            approved=False,
            dm_text="Your application was declined.",
        )


class ApplyPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Apply", style=discord.ButtonStyle.primary)
    async def apply_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(ApplicationModal())


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}.")


@bot.command()
async def panel(ctx: commands.Context):
    embed = discord.Embed(
        title="Apply for F2P clan!",
        description="Press the button below to apply.",
        color=discord.Color.blurple(),
    )
    view = ApplyPanelView()
    await ctx.send(embed=embed, view=view)


bot.run(TOKEN)