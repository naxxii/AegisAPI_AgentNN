from hypothesis import settings, HealthCheck, Phase

settings.register_profile(
    "ci",
    max_examples=25,  # <-- bump this
    suppress_health_check=[HealthCheck.too_slow],
    phases=(Phase.generate, Phase.shrink),
)
settings.load_profile("ci")