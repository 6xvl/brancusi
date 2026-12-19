--!strict
-- Puts a snapkit.py building together in Studio, and changes it later. For execute_luau in edit mode.
-- Paste this file, then call Kit.build / Kit.recolor / Kit.swap at the bottom. See ../snap-kits.md.
--
-- Every part's pivot is the piece's own start: floor level, on the wall line, +X along the wall, +Z out of it.
-- So PivotTo snaps: next piece = this pivot * CFrame.new(length, 0, 0).

local HttpService = game:GetService("HttpService")
local TURN = CFrame.Angles(0, math.pi, 0) -- the FBX import turns meshes half a turn about Y

type Look = { color: Color3, material: Enum.Material?, variant: string? }
type Piece = { size: { number }, mid: { number } }
type Place = { piece: string, role: string, x: number, y: number, z: number, turn: number, roll: number, length: number }

local Kit = {}

local function dress(part: BasePart, look: Look?)
	if not look then
		return
	end
	part.Color = look.color
	if look.material then
		part.Material = look.material
	end
	if look.variant then
		part.MaterialVariant = look.variant
	end
end

local function set(part: BasePart, info: Piece, length: number)
	part.Size = Vector3.new(info.size[1] * length, info.size[2], info.size[3])
	part.PivotOffset = (CFrame.new(info.mid[1] * length, info.mid[2], info.mid[3]) * TURN):Inverse()
end

-- json: the text of place.json. pieces: a folder with the imported meshes, named as in the kit. origin: the plan's 0, 0 at
-- floor level. looks: role -> colour and material ("Inside_Wall", "Outside_Base", "Door_Frame").
-- Returns the model, not parented yet: check it, then parent it.
function Kit.build(json: string, pieces: Instance, origin: CFrame, looks: { [string]: Look }): Model
	local data = HttpService:JSONDecode(json)
	local model = Instance.new("Model")
	model.Name = "Building"
	for name in data.pieces do
		assert(pieces:FindFirstChild(name), "the kit folder has no piece called " .. name)
	end
	for _, p: Place in data.place do
		local info: Piece = data.pieces[p.piece]
		local folder = model:FindFirstChild(p.role)
		if not folder then
			folder = Instance.new("Folder")
			folder.Name = p.role
			folder.Parent = model
		end
		local part = (pieces:FindFirstChild(p.piece) :: BasePart):Clone()
		part.Name = p.piece
		part.Anchored = true
		part.CanTouch = false
		part.CanCollide = false -- one plain invisible part per wall is the collider
		part.CanQuery = false
		part:SetAttribute("Piece", p.piece)
		part:SetAttribute("Length", p.length)
		set(part, info, p.length)
		part:PivotTo(origin * CFrame.new(p.x, p.y, p.z) * CFrame.Angles(0, math.rad(p.turn), 0) * CFrame.Angles(0, 0, math.rad(p.roll)))
		dress(part, looks[p.role])
		part.Parent = folder
	end
	return model
end

-- One colour change for a whole role: Kit.recolor(house, "Outside_Wall", { color = Color3.fromHex("c9d6c3") })
function Kit.recolor(model: Model, role: string, look: Look)
	local folder = model:FindFirstChild(role)
	if not folder then
		warn("no role called " .. role .. " in " .. model:GetFullName())
		return
	end
	for _, part in folder:GetChildren() do
		dress(part :: BasePart, look)
	end
end

-- Puts another piece where this one stands (a window for a door, another frame style). Both must be equally wide.
function Kit.swap(part: BasePart, json: string, pieces: Instance, name: string): BasePart?
	local info: Piece? = HttpService:JSONDecode(json).pieces[name]
	local mesh = pieces:FindFirstChild(name)
	if not (info and mesh) then
		warn("the kit has no piece called " .. name)
		return nil
	end
	local length = part:GetAttribute("Length") :: number
	if math.abs(info.size[1] * length - part.Size.X) > 0.01 then
		warn(string.format("%s is %.2f wide, the gap is %.2f", name, info.size[1] * length, part.Size.X))
		return nil
	end
	local new = mesh:Clone() :: BasePart
	new.Name = name
	new.Anchored = true
	new.CanTouch, new.CanCollide, new.CanQuery = false, false, false
	new:SetAttribute("Piece", name)
	new:SetAttribute("Length", length)
	set(new, info, length)
	new:PivotTo(part:GetPivot())
	dress(new, { color = part.Color, material = part.Material, variant = part.MaterialVariant })
	new.Parent = part.Parent
	part:Destroy()
	return new
end

return Kit
