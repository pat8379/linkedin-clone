from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import accepted_peer_ids, can_see_post, get_visible_post
from app.db import get_db
from app.deps import get_current_user
from app.models import Comment, Post, PostLike, User
from app.present import person_brief
from app.schemas import CommentIn, CommentOut, FeedOut, LikeOut, PostIn, PostOut

router = APIRouter(tags=["posts"])


def _counts(db: Session, viewer: User, posts: list[Post]) -> list[PostOut]:
    if not posts:
        return []
    post_ids = [post.id for post in posts]
    author_ids = {post.author_id for post in posts}
    authors = {
        user.id: user for user in db.scalars(select(User).where(User.id.in_(author_ids))).all()
    }
    like_counts = {
        post_id: count
        for post_id, count in db.execute(
            select(PostLike.post_id, func.count())
            .where(PostLike.post_id.in_(post_ids))
            .group_by(PostLike.post_id)
        ).all()
    }
    comment_counts = {
        post_id: count
        for post_id, count in db.execute(
            select(Comment.post_id, func.count())
            .where(Comment.post_id.in_(post_ids))
            .group_by(Comment.post_id)
        ).all()
    }
    liked = set(
        db.scalars(
            select(PostLike.post_id).where(
                PostLike.post_id.in_(post_ids),
                PostLike.user_id == viewer.id,
            )
        ).all()
    )
    return [
        PostOut(
            id=post.id,
            body=post.body,
            created_at=post.created_at,
            author=person_brief(authors[post.author_id]),
            like_count=int(like_counts.get(post.id, 0)),
            liked_by_me=post.id in liked,
            comment_count=int(comment_counts.get(post.id, 0)),
        )
        for post in posts
    ]


def _like_state(db: Session, post_id: UUID, viewer_id: UUID) -> LikeOut:
    count = db.scalar(
        select(func.count()).select_from(PostLike).where(PostLike.post_id == post_id)
    )
    liked = db.get(PostLike, (viewer_id, post_id)) is not None
    return LikeOut(like_count=int(count or 0), liked_by_me=liked)


@router.get("/feed", response_model=FeedOut)
def feed(
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> FeedOut:
    author_ids = accepted_peer_ids(db, viewer.id) | {viewer.id}
    posts = db.scalars(
        select(Post)
        .where(Post.author_id.in_(author_ids))
        .order_by(Post.created_at.desc(), Post.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return FeedOut(items=_counts(db, viewer, list(posts)))


@router.post("/posts", response_model=PostOut, status_code=201)
def create_post(
    payload: PostIn,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> PostOut:
    post = Post(author_id=viewer.id, body=payload.body)
    db.add(post)
    db.commit()
    db.refresh(post)
    return _counts(db, viewer, [post])[0]


@router.get("/posts/{post_id}", response_model=PostOut)
def get_post(
    post_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> PostOut:
    post = get_visible_post(db, viewer, post_id)
    return _counts(db, viewer, [post])[0]


@router.delete("/posts/{post_id}", status_code=204)
def delete_post(
    post_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> None:
    post = db.get(Post, post_id)
    if post is None or not can_see_post(db, viewer, post):
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != viewer.id:
        raise HTTPException(status_code=403, detail="You can only delete your own posts")
    db.delete(post)
    db.commit()


@router.post("/posts/{post_id}/like", response_model=LikeOut)
def like_post(
    post_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> LikeOut:
    post = get_visible_post(db, viewer, post_id)
    if db.get(PostLike, (viewer.id, post.id)) is None:
        db.add(PostLike(user_id=viewer.id, post_id=post.id))
        db.commit()
    return _like_state(db, post.id, viewer.id)


@router.delete("/posts/{post_id}/like", response_model=LikeOut)
def unlike_post(
    post_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> LikeOut:
    post = get_visible_post(db, viewer, post_id)
    existing = db.get(PostLike, (viewer.id, post.id))
    if existing is not None:
        db.delete(existing)
        db.commit()
    return _like_state(db, post.id, viewer.id)


@router.get("/posts/{post_id}/comments", response_model=list[CommentOut])
def list_comments(
    post_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> list[CommentOut]:
    post = get_visible_post(db, viewer, post_id)
    comments = db.scalars(
        select(Comment)
        .where(Comment.post_id == post.id)
        .order_by(Comment.created_at.asc(), Comment.id.asc())
    ).all()
    if not comments:
        return []
    author_ids = {comment.author_id for comment in comments}
    authors = {
        user.id: user for user in db.scalars(select(User).where(User.id.in_(author_ids))).all()
    }
    return [
        CommentOut(
            id=comment.id,
            body=comment.body,
            created_at=comment.created_at,
            author=person_brief(authors[comment.author_id]),
        )
        for comment in comments
    ]


@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=201)
def create_comment(
    post_id: UUID,
    payload: CommentIn,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> CommentOut:
    post = get_visible_post(db, viewer, post_id)
    comment = Comment(post_id=post.id, author_id=viewer.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        body=comment.body,
        created_at=comment.created_at,
        author=person_brief(viewer),
    )


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> None:
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    post = db.get(Post, comment.post_id)
    if post is None or not can_see_post(db, viewer, post):
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.author_id != viewer.id:
        raise HTTPException(status_code=403, detail="You can only delete your own comments")
    db.delete(comment)
    db.commit()
