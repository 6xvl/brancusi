--!strict
-- Building kit helpers for execute_luau in edit mode. See ../studio.md.

local TURN = CFrame.Angles(0, math.pi, 0) -- the FBX import turns meshes half a turn about Y

type Look = { name: string, material: Enum.Material, color: Color3 }

-- Builds a door or window frame from FrameCorner and FrameStraight (children of `pieces`).
-- base: floor level, middle of the opening, +Z out. width, top: the opening. thickness, depth: the frame.
-- bottom: nil = the sides run to the floor; a height = closed all round.
local function frame(parent: Instance, pieces: Instance, base: CFrame, width: number, top: number, thickness: number, depth: number, look: Look, bottom: number?)
	local t = thickness
	assert(width > 4 * t, "opening too narrow for the corners")
	local function put(piece: string, at: CFrame, size: Vector3)
		local part = (pieces:FindFirstChild(piece) :: MeshPart):Clone()
		part.Name = look.name
		part:SetAttribute("Piece", piece)
		part.Size = size
		part.CFrame = base * at * TURN
		part.Material = look.material
		part.Color = look.color
		part.Parent = parent
	end
	local corner = Vector3.new(3 * t, 3 * t, depth)
	local x = width / 2 - t / 2
	put("FrameCorner", CFrame.new(x, top - t / 2, 0), corner)
	put("FrameCorner", CFrame.new(-x, top - t / 2, 0) * TURN, corner)
	put("FrameStraight", CFrame.new(0, top + t / 2, 0), Vector3.new(width - 4 * t, t, depth))
	local low, high = 0, top - 2 * t
	if bottom then
		low = bottom + 2 * t
		put("FrameCorner", CFrame.new(-x, bottom + t / 2, 0) * CFrame.Angles(0, 0, math.pi), corner)
		put("FrameCorner", CFrame.new(x, bottom + t / 2, 0) * CFrame.Angles(math.pi, 0, 0), corner)
		put("FrameStraight", CFrame.new(0, bottom - t / 2, 0) * CFrame.Angles(0, 0, math.pi), Vector3.new(width - 4 * t, t, depth))
	end
	assert(high > low, "opening too low for the corners")
	for _, side in { 1, -1 } do
		put("FrameStraight", CFrame.new(side * (width / 2 + t / 2), (low + high) / 2, 0) * CFrame.Angles(0, 0, -side * math.pi / 2), Vector3.new(high - low, t, depth))
	end
end

type Box = { part: BasePart, low: Vector3, high: Vector3 }

-- Lists visible faces of square-on parts that are level (FLUSH: may flicker) or nearly level (lip: pokes out a little).
-- Read only. Works on bounding boxes; slow above about 400 parts, so scan one building at a time.
local function scan(root: Instance, origin: CFrame): { string }
	local boxes: { Box } = {}
	for _, part in root:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local cf, half = origin:ToObjectSpace(part.CFrame), part.Size / 2
			local r, u, l = cf.RightVector, cf.UpVector, cf.LookVector
			local function square(v: Vector3): boolean
				return math.max(math.abs(v.X), math.abs(v.Y), math.abs(v.Z)) > 0.999
			end
			if square(r) and square(u) then
				local reach = r:Abs() * half.X + u:Abs() * half.Y + l:Abs() * half.Z
				table.insert(boxes, { part = part, low = cf.Position - reach, high = cf.Position + reach })
			end
		end
	end
	local axes = { "X", "Y", "Z" }
	local seen: { [string]: number }, where: { [string]: string } = {}, {}
	for i, a in boxes do
		for j = i + 1, #boxes do
			local b = boxes[j]
			local low, high = a.low:Max(b.low) :: any, a.high:Min(b.high) :: any
			for k, e in axes do
				local f, g = axes[k % 3 + 1], axes[(k + 1) % 3 + 1]
				local w, h = high[f] - low[f], high[g] - low[g]
				if w < -0.002 or h < -0.002 or math.max(w, h) < 0.1 then
					continue
				end
				for side, out in { low = -1, high = 1 } do
					local p, q = (a :: any)[side][e], (b :: any)[side][e]
					local gap = math.abs(p - q)
					local flush = gap < 0.004 and w > 0.02 and h > 0.02
					if not flush and (gap < 0.004 or gap > 0.035) then
						continue
					end
					local at: any = { [e] = (if out > 0 then math.max(p, q) else math.min(p, q)) + out * 0.02, [f] = (low[f] + high[f]) / 2, [g] = (low[g] + high[g]) / 2 }
					local spot = Vector3.new(at.X, at.Y, at.Z)
					local hidden = false
					for _, c in boxes do
						if c.part.Transparency < 0.05 and spot:Max(c.low) == spot and spot:Min(c.high) == spot then
							hidden = true
							break
						end
					end
					if not hidden then
						local key = string.format("%s %s + %s %s%s", if flush then "FLUSH" else "lip", a.part.Name, b.part.Name, e, if out > 0 then "+" else "-")
						seen[key] = (seen[key] or 0) + 1
						where[key] = where[key] or string.format("%.2f x %.2f at %.2f, %.2f, %.2f, gap %.3f", w, h, spot.X, spot.Y, spot.Z, gap)
					end
				end
			end
		end
	end
	local lines = {}
	for key, count in seen do
		table.insert(lines, string.format("%s x%d  %s", key, count, where[key]))
	end
	table.sort(lines)
	return lines
end

return { frame = frame, scan = scan }
