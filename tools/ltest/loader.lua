local loader = {}

function loader.new_env(names, parent)
	local values = {}
	local declared = {}
	local local_names = {}
	for _, name in ipairs(names) do
		local_names[name] = true
	end
	return setmetatable({}, {
		__index = function(_, key)
			if declared[key] then
				return values[key]
			end
			return parent[key]
		end,
		__newindex = function(_, key, value)
			if local_names[key] then
				values[key] = value
				declared[key] = true
			else
				parent[key] = value
			end
		end,
	})
end

function loader.load_file(path, env)
	local chunk, err = loadfile(path, "t", env or _G)
	if not chunk then
		error(err, 0)
	end
	return chunk()
end

function loader.load_code(code, chunk_name, env)
	local chunk, err = load(code, chunk_name, "t", env or _G)
	if not chunk then
		error(err, 0)
	end
	return chunk()
end

return loader
