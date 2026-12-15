"""Alternative scripted policies for the cutlery task, one module per owner.

Each module defines one state machine class that ``scripts/datagen/generate.py`` can run with
``--scripted_policy <name>`` once the data owner registers it in ``simulator/datagen/selection.py``.
Start from ``selector_example.py``: it lists every call the generator makes, in order.

Lifecycle, traced from ``scripts/datagen/generate.py`` (commit 60e3e6e):

1. ``sm = Factory()`` or ``Factory(**params)`` after the env, recorder and ``env.initialize()``.
2. ``sm.setup(env)`` once. The original moves the arm to its rest pose and steps the sim once.
3. ``env.reset(); sm.reset()`` before the first episode and after every episode.
4. While ``not sm.is_episode_done``: ``sm.pre_step(env)``, ``actions = sm.get_action(env)``,
   ``env.step(actions)``, ``sm.advance()``. The generator then sets ``sm._episode_done = True``
   itself when a ``task_object_names`` object falls below z = 0, so keep that attribute.
5. When ``sm.is_episode_done``: ``sm.success_mask(env)`` (``(num_envs,)`` bool) decides which envs are
   saved (with ``--accept_on state_machine``, the default), then ``episode_info()`` is logged if defined,
   then ``env.reset(); sm.reset()``.

Contract: ``get_action`` returns a float tensor of shape ``(num_envs, 8)`` on ``env.device``: seven
absolute arm joint targets in radians, then the gripper command (+1 open, -1 close). All envs run in
lockstep and share one episode clock. Shared code owns the environment, scene sampling, cameras,
recorder, success check and shutdown: a variant never edits them.

Randomness: the original state machine draws its grasp-yaw jitter from torch's global generator, the same
stream the object-position reset uses during collection. Draw a variant's own random choices from
``EpisodeRng`` (``episode_rng.py``) instead, so they do not shift later start positions.
"""
