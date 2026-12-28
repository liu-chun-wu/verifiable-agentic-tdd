from rest_framework import serializers 
from .models import User, Note, Tag, NoteTag, NoteImage  # ✅ 加入 NoteImage


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name']


class NoteImageSerializer(serializers.ModelSerializer):  # ✅ 新增 NoteImage 序列化器
    class Meta:
        model = NoteImage
        fields = ['id', 'image', 'uploaded_at']


class NoteSerializer(serializers.ModelSerializer):
    tags = TagSerializer(many=True, read_only=True)
    tag_names = serializers.ListField(child=serializers.CharField(), write_only=True)
    parent = serializers.PrimaryKeyRelatedField(queryset=Note.objects.all(), allow_null=True, required=False)
    images = NoteImageSerializer(many=True, read_only=True)  # ✅ 額外加上筆記中的圖片欄位

    class Meta:
        model = Note
        fields = [
            'id', 'user', 'title', 'content', 'parent', 'tags', 'tag_names',
            'images',  # ✅ 確保圖片資料也包含在筆記的輸出中
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_fields(self):
        fields = super().get_fields()
        # S1-R3/S1-R4: only the session user's notes can be a parent. Another
        # user's note then fails exactly like a note that does not exist.
        request = self.context.get('request')
        user_id = request.session.get('user_id') if request is not None else None
        fields['parent'].queryset = Note.objects.filter(user_id=user_id)
        # S3-R2/S3-R5: the only user a write can name as owner is the session
        # user. Another user's id then fails exactly like an id that matches
        # no user (S3-R3/S3-R6).
        fields['user'].queryset = User.objects.filter(pk=user_id)
        return fields

    def validate_parent(self, parent):
        # S1-R5/S1-R6: on update, the new parent must not be the note itself
        # or one of its descendants. Walk up from the requested parent; the
        # visited set stops on loops stored before this rule existed.
        if parent is None or self.instance is None:
            return parent
        node, visited = parent, set()
        while node is not None and node.pk not in visited:
            if node.pk == self.instance.pk:
                raise serializers.ValidationError(
                    'A note cannot be placed under itself or one of its descendants.')
            visited.add(node.pk)
            node = node.parent
        return parent

    def create(self, validated_data):
        tag_names = validated_data.pop('tag_names', [])
        user = validated_data['user']
        note = Note.objects.create(**validated_data)
        for name in tag_names:
            tag, _ = Tag.objects.get_or_create(user=user, name=name)
            NoteTag.objects.create(note=note, tag=tag)
        return note

    def update(self, instance, validated_data):
        tag_names = validated_data.pop('tag_names', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tag_names is not None:
            instance.note_tags.all().delete()
            for name in tag_names:
                tag, _ = Tag.objects.get_or_create(user=instance.user, name=name)
                NoteTag.objects.create(note=instance, tag=tag)
        return instance


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'created_at']
        read_only_fields = ['id', 'created_at']
