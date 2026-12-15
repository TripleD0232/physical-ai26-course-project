# LeRobot 0.4.4 and LeIsaac API inspection (SOURCE INSPECTION ONLY, nothing executed or installed)

## Extracted sources
- <pkgsrc>/lerobot-0.4.4/ (unzipped wheel lerobot-0.4.4-py3-none-any.whl; package at <pkgsrc>/lerobot-0.4.4/lerobot/, entry points at <pkgsrc>/lerobot-0.4.4/lerobot-0.4.4.dist-info/entry_points.txt)
- <pkgsrc>/dl/lerobot-0.4.4-py3-none-any.whl (downloaded wheel)
- <pkgsrc>/leisaac/ (git clone, checked out 24d3bcd3f1e4585740fc79921782c41617237812 "change the location of news. (#153)"; package at source/leisaac/leisaac/)

Pins read: pyproject.toml:13 lerobot==0.4.4; requirements-sim.txt:151 leisaac @ git+https://github.com/LightwheelAI/leisaac.git@24d3bcd3...#subdirectory=source/leisaac; requirements-sim.txt:152 lerobot==0.4.4.
Paths below: L = lerobot-0.4.4/lerobot/, I = leisaac/source/leisaac/leisaac/.

## 2a. LeRobotDataset (L datasets/lerobot_dataset.py)
- CODEBASE_VERSION = "v3.0" (:83).
- LeRobotDataset.__init__ (:567): repo_id: str, root=None, episodes: list[int]|None=None, image_transforms=None, delta_timestamps=None, tolerance_s: float=1e-4, revision: str|None=None, force_cache_sync=False, download_videos=True, video_backend: str|None=None, batch_encoding_size=1, vcodec="libsvtav1", streaming_encoding=False, encoder_queue_maxsize=30, encoder_threads=None.
- root default = HF_LEROBOT_HOME / repo_id (:70-ish in init; HF_LEROBOT_HOME from env var HF_LEROBOT_HOME, L utils/constants.py:67). revision defaults to CODEBASE_VERSION ("v3.0" tag) (:714). If local files are missing/insufficient, it downloads from Hub (get_safe_version, then self.download(download_videos)) (:~745-755).
- Properties: meta.total_episodes (:271), meta.total_frames (:276), meta.total_tasks (:281), meta.fps (:236), meta.features (:241); LeRobotDataset.fps (:939), num_frames (:944; len(hf_dataset) if episodes subset else meta.total_frames), num_episodes (:956), features (:961).
- Tasks: meta/tasks.parquet is a pandas DataFrame indexed by task string with column task_index (load_tasks/write_tasks, L datasets/utils.py:336-344). get_task_index(task)->int|None (:300); save_episode_tasks(tasks) (:310) appends new strings with next index and rewrites parquet. Each frame row in data/*.parquet has an integer task_index referencing it.
- Layout (v3.0): data/chunk-XXX/file-XXX.parquet (many episodes per file), meta/episodes/chunk-XXX/file-XXX.parquet (per-episode: data/chunk_index, data/file_index, dataset_from_index, dataset_to_index, videos/<key>/chunk_index|file_index|from_timestamp|to_timestamp, stats/...), meta/info.json, meta/stats.json, meta/tasks.parquet, videos/<key>/chunk-XXX/file-XXX.mp4.
- LeRobotDataset.create (:1642) and LeRobotDatasetMetadata.create (:500): root.mkdir(parents=True, exist_ok=False) (:518) so an existing dataset dir raises FileExistsError. features are merged with DEFAULT_FEATURES (timestamp, frame_index, episode_index, index, task_index).
- finalize() (:1131) closes parquet writers; without it the dataset is invalid/unloadable.

## 2b. Editing tools (L datasets/dataset_tools.py, L datasets/aggregate.py, L scripts/lerobot_edit_dataset.py)
All Python functions write a NEW dataset (new root) and return a LeRobotDataset, except modify_tasks (in place).

| Function | Signature (file:line) |
|---|---|
| delete_episodes | dataset_tools.py:81 (dataset, episode_indices: list[int], output_dir=None, repo_id=None); default repo_id = f"{dataset.repo_id}_modified", output_dir default HF_LEROBOT_HOME/repo_id |
| split_dataset | :144 (dataset, splits: dict[str, float|list[int]], output_dir=None) -> dict[str, LeRobotDataset] |
| merge_datasets | :235 (datasets: list[LeRobotDataset], output_repo_id: str, output_dir=None); wrapper over aggregate_datasets |
| modify_features | :275 (dataset, add_features=None, remove_features=None, output_dir=None, repo_id=None) |
| add_features | :379 (dataset, features: dict[name -> (values|callable, feature_info)], output_dir=None, repo_id=None) |
| remove_feature | :419 (dataset, feature_names: str|list[str], output_dir=None, repo_id=None); refuses required features (:330) |
| modify_tasks | :1404 (dataset, new_task=None, episode_tasks: dict[int,str]|None=None); IN PLACE: rewrites meta/tasks.parquet and task_index column in data parquet |
| convert_image_to_video_dataset | :1530 |
| aggregate_datasets | aggregate.py:233 (repo_ids: list[str], aggr_repo_id: str, roots: list[Path]|None=None, aggr_root: Path|None=None, data_files_size_in_mb=None, video_files_size_in_mb=None, chunk_size=None) |

Note: there is NO add_feature (singular) in 0.4.4, only add_features, and no merge_datasets in aggregate.py (it is in dataset_tools.py). The CLI has operations: delete_episodes, split, merge, remove_feature, modify_tasks, convert_image_to_video, info (lerobot_edit_dataset.py OperationConfig subclasses). It has no add_feature/modify_features op.

### CLI lerobot-edit-dataset (scripts/lerobot_edit_dataset.py)
EditDatasetConfig(repo_id: str, operation, root: str|None=None, new_repo_id: str|None=None, push_to_hub: bool=False).
- delete_episodes / remove_feature: if new_repo_id is None the tool operates IN PLACE-ish: get_output_path (:~170) moves the existing dataset dir to "<dir>_old" (and shutil.rmtree's a pre-existing "<dir>_old"!) then writes the output at the original path. With new_repo_id: output at root/new_repo_id or HF_LEROBOT_HOME/new_repo_id. Prefer always passing --new_repo_id.
- split: output repo ids are f"{repo_id}_{split_name}" (hardcoded in split_dataset default location); no new_repo_id handling.
- merge: --repo_id is the OUTPUT repo id, --operation.repo_ids the inputs; each input loaded as LeRobotDataset(repo_id, root=cfg.root); output at root/repo_id or HF_LEROBOT_HOME/repo_id.
- --push_to_hub true calls LeRobotDataset(output_repo_id, root=output_dir).push_to_hub() (default False). The Python functions never push.

### (i) Custom (non observation.*) columns, e.g. object_position.fork (float32,(3,)), lighting.rect_light (2,), object_color.fork (3,)
Verdict from source: PRESERVED provided the keys are declared in info.json "features" (which the recorder does when they're in the features dict); UNKNOWN/likely error or drop if a parquet column is NOT declared in features.
- delete_episodes / split: _copy_and_reindex_data (dataset_tools.py:471) reads data parquet with pandas, filters rows, rewrites episode_index/index/task_index only, then _write_parquet (:913) which builds datasets.Dataset.from_dict(df.to_dict("list"), features=get_hf_features_from_features(meta.features)). meta.features = source features (LeRobotDatasetMetadata.create(features=dataset.meta.features)), so declared custom columns are carried through unchanged; shape (n,) float32 maps to datasets.Sequence(length=n, Value). Undeclared columns would make from_dict fail or be dropped (not verified by execution).
- merge/aggregate: aggregate.py validate_all_metadata (:47) requires IDENTICAL fps, robot_type and features dicts (so custom features must match exactly across inputs else ValueError). aggregate_data (:428) reads parquet with pandas/HF, update_data_df (:83) changes only episode_index, index, task_index. Custom columns preserved.
- remove_feature / modify_features can drop them intentionally. add_features can add per-frame columns (values array of length total frames or callable).
- Not executed, so dtype round trip is unverified.

### (ii) Videos and timestamp offsets
- delete_episodes: _copy_and_reindex_videos (:677) copies mp4 files untouched if every episode in the file is kept; files with mixed kept/deleted episodes are RE-ENCODED with PyAV (_keep_episodes_from_video_with_av :567, vcodec libsvtav1, yuv420p) and videos/<key>/from_timestamp/to_timestamp are recomputed cumulatively (:748-800). Needs av with libsvtav1; re-encoding is lossy.
- merge: aggregate_videos (:319) concatenates/copies mp4 files up to video_files_size_in_mb, and update_meta_data (aggregate.py:107) adds per-episode from/to_timestamp offsets (:201-221, latest_duration).
- Frame-level data timestamp column is per-episode (0-based) and untouched.

### (iii) meta/episodes and meta/stats
- delete/split: _copy_and_reindex_episodes_metadata (:809) rewrites meta/episodes with new indices, data/video chunk/file ids, timestamps; per-episode stats/* are carried over, then aggregate_stats over kept episodes is written as meta/stats.json, filtered to keys in dst_meta.features (:95-102). So stats are recomputed from per-episode stats (not from raw frames) and include custom features IF per-episode stats for them exist in the source.
- merge: finalize_aggregation (aggregate.py:625-651) sets stats = aggregate_stats([m.stats for m in all_metadata]); episode stats copied in meta/episodes.
- remove_feature / add_features: _copy_episodes_metadata_and_stats (:1050) (stats for removed keys dropped; for added features computed).

### (iv) Task index remapping
- delete/split: tasks of kept episodes are re-saved to a new tasks.parquet (order from set(), so indices may be reordered) and task_index column remapped via task_mapping (:471-520).
- merge: union of tasks via pd.concat(...).index.unique(), update_data_df remaps through task string -> new index (aggregate.py:83-100).

### (v) Output / hub
- New root each time (delete: default HF_LEROBOT_HOME/<repo_id>_modified; merge: aggr_root / output_dir). Source never modified by Python API except modify_tasks (in place). CLI delete/remove_feature without --new_repo_id renames the source to *_old. Hub push only via CLI --push_to_hub true or explicit push_to_hub().

## 2c. Hub helpers
- LeRobotDataset.push_to_hub (lerobot_dataset.py:796): (self, branch: str|None=None, tags: list|None=None, license: str|None="apache-2.0", tag_version: bool=True, push_videos: bool=True, private: bool=False, allow_patterns=None, upload_large_folder: bool=False, **card_kwargs). create_repo(exist_ok=True), uploads root (ignores images/), pushes dataset card, and (tag_version) deletes then recreates tag "v3.0" on the pushed revision. Defaults to PUBLIC (private=False).
- Load a specific revision: LeRobotDataset(repo_id, revision="<branch|tag|commit SHA>"). Caveat (:~745): if revision parses as a version (is_valid_version) it is resolved via get_safe_version; otherwise passed through verbatim to snapshot_download as a git ref, so a SHA works. If local cache exists in root, hub is not consulted; use force_cache_sync=True or a separate root.
- Version check: LeRobotDatasetMetadata.load_metadata calls check_version_compatibility(repo_id, self._version, CODEBASE_VERSION) (:165; utils.py:453). Raises BackwardCompatibilityError (backward_compatibility.py:42) if dataset major < current major (e.g. v2.1 dataset) and warns on minor mismatch. get_safe_version (utils.py:507) picks the newest compatible tag.

## 2d. dataset_to_policy_features (L datasets/utils.py:697)
Iterates features: dtype image/video -> VISUAL (must be 3D); key == "observation.environment_state" -> ENV; key.startswith("observation.") -> STATE; key.startswith("action") -> ACTION; ELSE continue (skipped). So custom columns (object_position.fork, lighting.rect_light, object_color.fork), plus timestamp/frame_index/episode_index/index/task_index, are NOT policy features. They remain in batches from the dataset's __getitem__ (hf_dataset columns) but policies ignore them. (Caveat: policies like pi0/smolvla/groot may use "task"; not related.)

## 2e. Console scripts (dist-info/entry_points.txt)
lerobot-calibrate, lerobot-dataset-viz, lerobot-edit-dataset, lerobot-eval, lerobot-find-cameras, lerobot-find-joint-limits, lerobot-find-port, lerobot-imgtransform-viz, lerobot-info, lerobot-record, lerobot-replay, lerobot-setup-can, lerobot-setup-motors, lerobot-teleoperate, lerobot-train, lerobot-train-tokenizer (each -> lerobot.scripts.<name_with_underscores>:main).

## 3a. StateMachineBase (I datagen/state_machine/base.py), verbatim
Abstract methods: setup(env), check_success(env)->bool, get_action(env)->torch.Tensor, advance(), reset(), property is_episode_done -> bool. Concrete no-op: pre_step(env).

```python
"""Abstract base class for task state machines in LeIsaac."""

from abc import ABC, abstractmethod

import torch


class StateMachineBase(ABC):
    """Abstract base class for task state machines in LeIsaac.

    A state machine encapsulates the step-by-step control logic for a task.
    It is designed to be decoupled from the simulation control flow: the caller
    is responsible for calling :meth:`get_action`, stepping the environment, and
    then calling :meth:`advance` to progress the internal state.

    Typical usage::

        sm = MyStateMachine()
        env.reset()
        sm.setup(env)
        while not sm.is_episode_done:
            sm.pre_step(env)
            actions = sm.get_action(env)
            env.step(actions)
            sm.advance()
        success = sm.check_success(env)
        sm.reset()
    """

    @abstractmethod
    def setup(self, env) -> None:
        """One-time setup after the environment is created.

        Use this for any calibration that requires a live env (e.g. FK
        calibration to compute rest-pose EE positions). Called once before
        the main recording loop starts.
        """
        raise NotImplementedError

    @abstractmethod
    def check_success(self, env) -> bool:
        """Evaluate whether the current episode was successful.

        Called at episode end (when :attr:`is_episode_done` is ``True``)
        before resetting. The implementation may temporarily teleport joints
        to a canonical pose for evaluation.
        """
        raise NotImplementedError

    def pre_step(self, env) -> None:
        """Optional per-step hook called before :meth:`get_action` and ``env.step``.

        Override to inject direct joint-state writes or other per-step
        overrides that must happen before the action is applied (e.g. blended
        home-pose control).  Default implementation is a no-op.
        """

    @abstractmethod
    def get_action(self, env) -> torch.Tensor:
        """Compute and return the action tensor for the current step.

        This method does **not** advance the internal state counter.
        Call :meth:`advance` after :meth:`env.step` to progress the machine.

        Args:
            env: The simulation environment instance. Must expose ``env.device``,
                ``env.num_envs``, and ``env.scene``.

        Returns:
            Action tensor of shape ``(num_envs, action_dim)``.
        """
        raise NotImplementedError

    @abstractmethod
    def advance(self) -> None:
        """Advance the internal step counter and manage state transitions.

        Should be called exactly once after each :meth:`env.step` call.
        Internally handles multi-phase and multi-object transitions,
        including any fast-forward optimisations.
        """
        raise NotImplementedError

    @abstractmethod
    def reset(self) -> None:
        """Reset the state machine to its initial state.

        Should be called before starting a new episode.
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def is_episode_done(self) -> bool:
        """Whether the state machine has completed a full episode cycle.

        Returns:
            ``True`` once the state machine has finished all phases of the task.
        """
        raise NotImplementedError
```

## 3b. LeRobotDatasetCfg and handler (I enhance/datasets/lerobot_dataset_handler.py)
LeRobotDatasetCfg (@configclass, :16-): repo_id: str = None; fps: int = 30; robot_type: str = "so101_follower"; features: dict = None; action_align: bool = False. (robot_type and features are overwritten by LeRobotRecorderManager.__init__ from env.cfg.robot_name and build_feature_from_env.)
LeRobotDatasetHandler.create(file_path, env_name=None, resume=False): file_path is IGNORED. resume=False -> LeRobotDataset.create(repo_id, fps, robot_type, features) with NO root => root = HF_LEROBOT_HOME/<repo_id> (default ~/.cache/huggingface/lerobot/<repo_id>, NOT datasets/<repo_id>; override with env HF_LEROBOT_HOME). If that dir exists: FileExistsError from Path.mkdir(exist_ok=False) (lerobot_dataset.py:518). resume=True -> LeRobotDataset(repo_id=repo_id) (loads local root, else tries Hub download). Resume is selected by EnhanceDatasetExportMode.EXPORT_SUCCEEDED_ONLY_RESUME. If lerobot is not importable it silently falls back to GenericDataRecorder (pickles to "<repo_id>_episode.pkl").
add_frame -> dataset.add_frame(frame); flush -> save_episode(parallel_encoding=False) (0.4.4 save_episode has parallel_encoding: bool = True at lerobot_dataset.py:1228, so the kwarg is accepted); clear -> clear_episode_buffer(); finalize -> dataset.finalize(); close -> finalize then drop. open() builds LeRobotDataset(repo_id) only.

## 3c. LeRobotRecorderManager (I enhance/managers/lerobot_recorder_manager.py)
- __init__(self, cfg, dataset_cfg: LeRobotDatasetCfg, env) (:14): temporarily sets cfg.dataset_export_mode=EXPORT_NONE for super().__init__; asserts mode in [EXPORT_SUCCEEDED_ONLY, EnhanceDatasetExportMode.EXPORT_SUCCEEDED_ONLY_RESUME]; sets handler class; resume = (mode == ..._RESUME); dataset_cfg.robot_type = env.cfg.robot_name; dataset_cfg.features = build_feature_from_env(env, dataset_cfg) (leisaac.utils.robot_utils); creates handler and calls create(None, resume=resume) immediately (so the dataset dir is created at manager construction); self._skip_frames = 5; self._env_steps_record = zeros(num_envs).
- record_post_step (:54): super().record_post_step(); only env index 0; increments step counter; the first 5 steps after each reset are skipped (<= _skip_frames); then frame = env.cfg.build_lerobot_frame(episode, dataset_cfg) -> handler.add_frame; clears episode _data. Env cfg must provide build_lerobot_frame; custom columns come from that function plus features from build_feature_from_env.
- export_episodes (:66): per env id, if episode.success -> handler.flush() (save_episode) and ++_exported_successful_episode_count[env_id]; else handler.clear() and ++_exported_failed_episode_count (starts at -1 to ignore first reset). Then episode buffer reset.
- finalize (:45): handler.finalize() (dataset.finalize()). Must be called or the dataset is not loadable.
- exported_successful_episode_count: inherited from isaaclab RecorderManager (property over _exported_successful_episode_count dict; here a per-env dict updated at :~80). Note only env 0 is recorded.

## 3d. LeRobot version pinning in LeIsaac
- I source/leisaac/pyproject.toml:45: optional extra lerobot = ["lerobot==0.4.2"]; lerobot-async extra pins grpcio/protobuf. Docs envhub_support.md:28 say pip install lerobot==0.4.1. lerobot is OPTIONAL in leisaac; code imports it in try/except.
- The course sim env overrides this: requirements-sim.txt:152 pins lerobot==0.4.4 alongside leisaac (installed from that git revision), so leisaac runs against lerobot 0.4.4, not its declared 0.4.2.
- Format: 0.4.2 and 0.4.4 both write codebase v3.0 (CODEBASE_VERSION v3.0 in 0.4.4; leisaac 0.4.2 target is also v3.x), so datasets written in the sim env load in the general env (both 0.4.4) with no mismatch. Risk is only API drift: leisaac was written for 0.4.2 and calls dataset.save_episode(parallel_encoding=False) and LeRobotDataset.create(repo_id, fps, robot_type, features) (no root); 0.4.4 does accept parallel_encoding (lerobot_dataset.py:1228). Datasets from older leisaac/lerobot (v2.1) would raise BackwardCompatibilityError.
- Default write location is HF_LEROBOT_HOME/<repo_id>, so set HF_LEROBOT_HOME (or choose a fresh repo_id) to control output and avoid FileExistsError.
